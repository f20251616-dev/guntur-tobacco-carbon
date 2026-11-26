/**************************************************************************
 * Guntur-region tobacco field mapping: Phase 2 prototype
 * Run in the Google Earth Engine Code Editor (code.earthengine.google.com)
 *
 * What it does:
 *   1. Builds monthly Sentinel-2 composites for one rabi season around Vinukonda
 *   2. Computes NDVI (vigour) and NDRE (red-edge, nitrogen status) per month
 *   3. Masks to cropland with Dynamic World
 *   4. Clusters pixels by their seasonal growth curve (no labels needed)
 *   5. Flags likely stalk burning after harvest with a burn index (dNBR)
 *   6. Optional: trains a random forest if you draw labelled points
 *
 * Expected tobacco signature (Burley, rabi): NDVI low in Oct, rising Nov,
 * peak Dec-Jan, falling by Feb-Mar as leaves are harvested.
 *
 * Honest limits: the clusters are unlabelled until you check them against
 * high-res imagery or field visits; chilli and Bengal gram share the rabi window.
 **************************************************************************/

// ---------- 1. Settings ----------
var CENTER = ee.Geometry.Point([79.74, 16.05]);   // Vinukonda, Palnadu (approx.)
var AOI = CENTER.buffer(15000).bounds();           // ~30 x 30 km box
var SEASON_START = '2024-06-01';                   // kharif + rabi 2024-25
var MONTHS = 12;                                   // Jun 2024 .. May 2025
var N_CLUSTERS = 8;
var SCALE = 20;                                    // m; red-edge band is 20 m

Map.centerObject(AOI, 11);
Map.addLayer(AOI, {color: 'yellow'}, 'AOI', false);

// ---------- 2. Sentinel-2 with SCL cloud mask ----------
function maskS2(img) {
  var scl = img.select('SCL');
  // keep vegetation(4), bare soil(5), water(6); drop cloud, shadow, cirrus, snow
  var ok = scl.eq(4).or(scl.eq(5)).or(scl.eq(6));
  return img.updateMask(ok).divide(10000)
            .copyProperties(img, ['system:time_start']);
}

function addIndices(img) {
  var ndvi = img.normalizedDifference(['B8', 'B4']).rename('NDVI');
  var ndre = img.normalizedDifference(['B8A', 'B5']).rename('NDRE');
  var nbr  = img.normalizedDifference(['B8', 'B12']).rename('NBR');
  return img.addBands([ndvi, ndre, nbr]);
}

var s2 = ee.ImageCollection('COPERNICUS/S2_SR_HARMONIZED')
  .filterBounds(AOI)
  .filterDate(SEASON_START, ee.Date(SEASON_START).advance(MONTHS, 'month'))
  .filter(ee.Filter.lt('CLOUDY_PIXEL_PERCENTAGE', 60))
  .map(maskS2)
  .map(addIndices);

print('Sentinel-2 scenes used:', s2.size());

// ---------- 3. Monthly median composites -> one stacked image ----------
var monthOffsets = ee.List.sequence(0, MONTHS - 1);

var monthly = ee.ImageCollection(monthOffsets.map(function (m) {
  var start = ee.Date(SEASON_START).advance(m, 'month');
  var end = start.advance(1, 'month');
  var subset = s2.filterDate(start, end).select(['NDVI', 'NDRE', 'NBR']);
  // A fully cloudy month has no scenes: return a fully masked image instead of crashing
  var empty = ee.Image.constant([0, 0, 0]).rename(['NDVI', 'NDRE', 'NBR']).toFloat().updateMask(0);
  var comp = ee.Image(ee.Algorithms.If(subset.size().gt(0), subset.median().toFloat(), empty));
  return comp.set('month', start.format('YYYY-MM'))
             .set('n_scenes', subset.size())
             .set('system:time_start', start.millis());
}));

// Stack NDVI and NDRE for the rabi months (Oct..Mar) as classification features
var rabi = monthly.filterDate('2024-10-01', '2025-04-01');
var ndviStack = rabi.select('NDVI').toBands();
var ndreStack = rabi.select('NDRE').toBands();

// Phenology summary features
var ndviMax  = rabi.select('NDVI').max().rename('NDVI_max');
var ndviMin  = rabi.select('NDVI').min().rename('NDVI_min');
var ndviAmp  = ndviMax.subtract(ndviMin).rename('NDVI_amp');
var kharifNDVI = monthly.filterDate('2024-07-01', '2024-10-01')
                        .select('NDVI').median().rename('NDVI_kharif');

var features = ndviStack.addBands(ndreStack)
  .addBands([ndviMax, ndviAmp, kharifNDVI])
  .unmask(0);   // gap-fill cloudy months with 0 so clustering runs

// ---------- 4. Cropland mask (Dynamic World) ----------
var dw = ee.ImageCollection('GOOGLE/DYNAMICWORLD/V1')
  .filterBounds(AOI)
  .filterDate('2024-10-01', '2025-03-31')
  .select('label')
  .mode();
var cropMask = dw.eq(4);   // 4 = crops
Map.addLayer(cropMask.selfMask().clip(AOI), {palette: ['#d9b26f']}, 'Cropland (Dynamic World)', false);

var feat = features.updateMask(cropMask).clip(AOI);

// ---------- 5. Unsupervised clustering on the growth curve ----------
var sample = feat.sample({region: AOI, scale: SCALE, numPixels: 6000, seed: 42, geometries: false});
var clusterer = ee.Clusterer.wekaKMeans(N_CLUSTERS).train(sample);
var clusters = feat.cluster(clusterer).rename('cluster');

Map.addLayer(clusters.randomVisualizer(), {}, 'Phenology clusters');

// Mean NDVI curve per cluster -> look for the Burley shape (peak Dec-Jan)
var curveImg = rabi.select('NDVI').toBands().addBands(clusters);
var curves = curveImg.reduceRegion({
  // 6 rabi NDVI bands (Oct..Mar) are inputs 0-5; the cluster band is input 6
  reducer: ee.Reducer.mean().repeat(6).group({groupField: 6, groupName: 'cluster'}),
  geometry: AOI, scale: 60, maxPixels: 1e10
});
print('Mean rabi NDVI by cluster (Oct..Mar band order):', curves);

// Area per cluster (acres) to compare with district Burley statistics
var areaImg = ee.Image.pixelArea().divide(4046.86).addBands(clusters);
var areas = areaImg.reduceRegion({
  reducer: ee.Reducer.sum().group({groupField: 1, groupName: 'cluster'}),
  geometry: AOI, scale: SCALE, maxPixels: 1e10
});
print('Area per cluster (acres):', areas);

// ---------- 6. Post-harvest burn detection (dNBR) ----------
// Pre = Jan (crop standing), Post = Apr (after harvest). dNBR > 0.27 ~ moderate burn.
var nbrPre  = monthly.filterDate('2025-01-01', '2025-02-01').first().select('NBR');
var nbrPost = monthly.filterDate('2025-04-01', '2025-05-01').first().select('NBR');
var dNBR = nbrPre.subtract(nbrPost).rename('dNBR').updateMask(cropMask).clip(AOI);
var burnFlag = dNBR.gt(0.27).selfMask();
Map.addLayer(burnFlag, {palette: ['red']}, 'Likely post-harvest burning (dNBR>0.27)');
// Note: harvest alone also drops NBR. Treat this as a screening layer and
// confirm with Sentinel-2 true colour (black scars) or FIRMS fire points.
var firms = ee.ImageCollection('FIRMS').filterBounds(AOI)
  .filterDate('2025-02-01', '2025-05-31').select('T21').max().clip(AOI);
Map.addLayer(firms.selfMask(), {palette: ['orange']}, 'FIRMS active fire Feb-May 2025', false);

// ---------- 7. Chart: NDVI curve at a clicked point ----------
print(ui.Chart.image.series({
  imageCollection: monthly.select(['NDVI', 'NDRE']),
  region: CENTER.buffer(100), reducer: ee.Reducer.mean(), scale: SCALE
}).setOptions({title: 'Monthly NDVI / NDRE at Vinukonda centre', lineWidth: 2, pointSize: 4}));

Map.onClick(function (coords) {
  var pt = ee.Geometry.Point([coords.lon, coords.lat]);
  print(ui.Chart.image.series({
    imageCollection: monthly.select(['NDVI', 'NDRE']),
    region: pt.buffer(30), reducer: ee.Reducer.mean(), scale: SCALE
  }).setOptions({title: 'NDVI / NDRE at ' + coords.lat.toFixed(4) + ', ' + coords.lon.toFixed(4)}));
});

// ---------- 8. OPTIONAL: supervised random forest ----------
// Draw point layers with the geometry tools named exactly: tobacco, chilli, gram, other
// (each a FeatureCollection with property "class": 1,2,3,0). Then set USE_RF = true.
var USE_RF = false;
if (USE_RF) {
  var labelled = tobacco.merge(chilli).merge(gram).merge(other);   // eslint-disable-line no-undef
  var training = feat.sampleRegions({collection: labelled, properties: ['class'], scale: SCALE});
  var split = training.randomColumn('rnd', 7);
  var trainSet = split.filter(ee.Filter.lt('rnd', 0.7));
  var testSet  = split.filter(ee.Filter.gte('rnd', 0.7));
  var rf = ee.Classifier.smileRandomForest(200).train(trainSet, 'class', feat.bandNames());
  var classified = feat.classify(rf);
  Map.addLayer(classified.eq(1).selfMask(), {palette: ['#2e7d32']}, 'RF: tobacco');
  var cm = testSet.classify(rf).errorMatrix('class', 'classification');
  print('Confusion matrix:', cm, 'Overall accuracy:', cm.accuracy(), 'Kappa:', cm.kappa());
  var tobaccoAcres = ee.Image.pixelArea().divide(4046.86).updateMask(classified.eq(1))
    .reduceRegion({reducer: ee.Reducer.sum(), geometry: AOI, scale: SCALE, maxPixels: 1e10});
  print('RF tobacco area in AOI (acres):', tobaccoAcres);
}

// ---------- 9. Exports for the Python pipeline ----------
// Scenes per month (shows which months were too cloudy)
print('Scenes per month:', monthly.aggregate_array('month'), monthly.aggregate_array('n_scenes'));

// Per-cluster table: area + mean NDVI for every month Jun..May -> one CSV
var allNdvi = monthly.select('NDVI').toBands();
var stats = ee.FeatureCollection(ee.List.sequence(0, N_CLUSTERS - 1).map(function (c) {
  var m = clusters.eq(ee.Number(c));
  var means = allNdvi.updateMask(m).reduceRegion({
    reducer: ee.Reducer.mean(), geometry: AOI, scale: 60, maxPixels: 1e10});
  var acres = ee.Image.pixelArea().divide(4046.86).updateMask(m).reduceRegion({
    reducer: ee.Reducer.sum(), geometry: AOI, scale: SCALE, maxPixels: 1e10}).get('area');
  return ee.Feature(null, means).set('cluster', c).set('acres', acres);
}));
Export.table.toDrive({collection: stats, description: 'guntur_cluster_stats',
  fileFormat: 'CSV'});

Export.image.toDrive({image: clusters.toInt(), description: 'guntur_phenology_clusters',
  region: AOI, scale: SCALE, maxPixels: 1e10});
Export.image.toDrive({image: rabi.select('NDVI').toBands().clip(AOI).toFloat(),
  description: 'guntur_rabi_ndvi_stack', region: AOI, scale: SCALE, maxPixels: 1e10});
Export.image.toDrive({image: dNBR.toFloat(), description: 'guntur_dnbr_2025',
  region: AOI, scale: SCALE, maxPixels: 1e10});
