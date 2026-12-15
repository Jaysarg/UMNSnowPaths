import csv
from qgis.core import (
    QgsFeature,
    QgsGeometry,
    QgsProject,
    QgsVectorLayer,
)


csv_path = "three_teir.csv" 

tour = []
with open(csv_path, mode="r", newline="", encoding="utf-8-sig") as f:
  reader = csv.DictReader(f)
  for row in reader:
    u = int(row["startNode"].strip())
    v = int(row[" endNode"].strip())
    tour.append((u, v))


src_layer = QgsProject.instance().mapLayersByName("paths")[0]
edge_lookup = {}

for feat in src_layer.getFeatures():
  u = feat["from_node"]
  v = feat["to_node"]
  geom = feat.geometry()
  pts = geom.asMultiPolyline()[0] if geom.isMultipart() else geom.asPolyline()

  edge_lookup[(u, v)] = pts
  edge_lookup[(v, u)] = list(reversed(pts))

merged_pts = []
for i, (u, v) in enumerate(tour):
  if (u, v) not in edge_lookup:
    raise KeyError(
        f"Edge ({u}, {v}) from CSV was not found in the 'paths' layer."
    )
  pts = edge_lookup[(u, v)]
  merged_pts.extend(pts if i == 0 else pts[1:])

crs_id = src_layer.crs().authid()
out_layer = QgsVectorLayer(
    f"LineString?crs={crs_id}", "animated_tour", "memory"
)
provider = out_layer.dataProvider()

out_feat = QgsFeature()
out_feat.setGeometry(QgsGeometry.fromPolylineXY(merged_pts))
provider.addFeatures([out_feat])
out_layer.updateExtents()

QgsProject.instance().addMapLayer(out_layer)
print(
    f"Created 'animated_tour' with {len(tour)} segments and"
    f" {len(merged_pts)} vertices!"
)
