/**************************************************************************
 * ADD-ON: paste this at the very BOTTOM of guntur_tobacco_phase2_prototype.js
 * (it reuses AOI, monthly, clusters and cropMask from that script), then Run.
 *
 * Builds the tobacco mask chosen in Option B:
 *   cluster 1 (rabi crop harvested Feb-Mar) AND still green in February (NDVI >= 0.65)
 * and exports two small CSVs:
 *   guntur_climate_normals : 10-year (2015-2024) monthly rain, temperature, PET
 *   guntur_soil_fire       : SoilGrids soil under tobacco + FIRMS fire share
 **************************************************************************/

// ---- Tobacco mask (Option B) ----
var febNDVI = monthly.filterDate('2025-02-01', '2025-03-01').first().select('NDVI');
var tobacco = clusters.eq(1).and(febNDVI.gte(0.65)).selfMask().rename('tobacco');
Map.addLayer(tobacco, {palette: ['#00ff66']}, 'Tobacco (Option B)');

// ---- 10-year monthly climate normals over the AOI ----
var era = ee.ImageCollection('ECMWF/ERA5_LAND/MONTHLY_AGGR').filterDate('2015-01-01', '2025-01-01');
var chirps = ee.ImageCollection('UCSB-CHG/CHIRPS/PENTAD').filterDate('2015-01-01', '2025-01-01');

var climate = ee.FeatureCollection(ee.List.sequence(1, 12).map(function (m) {
  m = ee.Number(m);
  var e = era.filter(ee.Filter.calendarRange(m, m, 'month'));
  var tC = e.select('temperature_2m').mean().subtract(273.15);
  var tmaxC = e.select('temperature_2m_max').mean().subtract(273.15);
  var tminC = e.select('temperature_2m_min').mean().subtract(273.15);
  var petMm = e.select('potential_evaporation_sum').mean().multiply(-1000);
  // CHIRPS pentads: sum all pentads in this month over 10 years, divide by 10
  var rainMm = chirps.filter(ee.Filter.calendarRange(m, m, 'month'))
                     .select('precipitation').sum().divide(10);
  var img = tC.rename('temp_mean_c').addBands(tmaxC.rename('temp_max_c'))
    .addBands(tminC.rename('temp_min_c')).addBands(petMm.rename('pet_mm'))
    .addBands(rainMm.rename('rain_mm'));
  var vals = img.reduceRegion({reducer: ee.Reducer.mean(), geometry: AOI,
                               scale: 5000, maxPixels: 1e9});
  return ee.Feature(null, vals).set('month', m);
}));
print('Climate normals (2015-2024):', climate);
Export.table.toDrive({collection: climate, description: 'guntur_climate_normals', fileFormat: 'CSV'});

// ---- SoilGrids under tobacco fields (0-30 cm layers) ----
function sg(asset, prefix) {
  return ee.Image(asset).select([prefix + '_0-5cm_mean', prefix + '_5-15cm_mean', prefix + '_15-30cm_mean']);
}
var clay = sg('projects/soilgrids-isric/clay_mean', 'clay');    // g/kg
var soc  = sg('projects/soilgrids-isric/soc_mean', 'soc');      // dg/kg
var bdod = sg('projects/soilgrids-isric/bdod_mean', 'bdod');    // cg/cm3
var ph   = sg('projects/soilgrids-isric/phh2o_mean', 'phh2o');  // pH x 10
var soil = clay.addBands(soc).addBands(bdod).addBands(ph);

var tobaccoAt250 = tobacco.unmask(0).reduceResolution({reducer: ee.Reducer.mean(), maxPixels: 1024})
  .reproject({crs: clay.projection()}).gt(0.3);   // 250 m cells that are >30% tobacco
var soilStats = soil.updateMask(tobaccoAt250).reduceRegion({
  reducer: ee.Reducer.mean(), geometry: AOI, scale: 250, maxPixels: 1e10});

// ---- FIRMS fires on tobacco, Feb-May 2025 ----
var fire = ee.ImageCollection('FIRMS').filterDate('2025-02-01', '2025-06-01')
  .select('T21').count().gt(0).unmask(0).rename('fire');
var fireShare = fire.updateMask(tobacco).reduceRegion({
  reducer: ee.Reducer.mean(), geometry: AOI, scale: 1000, maxPixels: 1e10});
var tobaccoAcres = ee.Image.pixelArea().divide(4046.86).updateMask(tobacco).reduceRegion({
  reducer: ee.Reducer.sum(), geometry: AOI, scale: 20, maxPixels: 1e10});

var soilFire = ee.FeatureCollection([ee.Feature(null, soilStats)
  .set('fire_share_of_tobacco_1km', fireShare.get('fire'))
  .set('tobacco_acres', tobaccoAcres.get('area'))]);
print('Soil + fire on tobacco:', soilFire);
Export.table.toDrive({collection: soilFire, description: 'guntur_soil_fire', fileFormat: 'CSV'});
