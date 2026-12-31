#!/usr/bin/env python3
"""Create the Grafana datasource 'ZMON-InfluxDB' (Flux, bucket zmon, read-only token) and the dashboard 'zmon-proto1' (one chart per board and quantity, 'Unit' list).
Run ON the workstation. The Grafana admin password comes from the environment (GRAFANA_PW), the read token from the file given as argv[1].
Idempotent: an existing datasource is kept, the dashboard is overwritten.
"""
import base64, json, os, sys, urllib.request, urllib.error

G = "http://127.0.0.1:3000"
AUTH = "Basic " + base64.b64encode(("admin:" + os.environ["GRAFANA_PW"]).encode()).decode()
DS_UID = "zmon-influx"


def call(method, path, body=None):
    req = urllib.request.Request(G + path, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": AUTH, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


st, _ = call("GET", f"/api/datasources/uid/{DS_UID}")
if st == 200:
    print("datasource exists, kept")
else:
    token = open(sys.argv[1]).read().strip()
    st, r = call("POST", "/api/datasources", {
        "name": "ZMON-InfluxDB", "uid": DS_UID, "type": "influxdb", "access": "proxy", "url": "http://localhost:8086",
        "jsonData": {"version": "Flux", "organization": "zax", "defaultBucket": "zmon"}, "secureJsonData": {"token": token}})
    print("datasource create", st, r.get("message", ""))
    if st != 200:
        sys.exit(1)

ds = {"type": "influxdb", "uid": DS_UID}
BASE = ('from(bucket: "zmon")\n'
        '  |> range(start: v.timeRangeStart, stop: v.timeRangeStop)\n'
        '  |> filter(fn: (r) => r._measurement == "zmon" and r._field == "value")\n')
# quantity = end of the sensor name: -h humidity, -p pressure, all others temperature
# (shortcut: a renamed I2C row loses its quantity; when the unit publishes it, filter on a tag instead)


def var(name, label, query, hide=0):
    return {"type": "query", "name": name, "label": label, "datasource": ds, "query": query, "definition": query,
            "multi": True, "includeAll": True, "refresh": 2, "sort": 1, "hide": hide, "current": {"text": ["All"], "value": ["$__all"]}}


def has(end):
    return BASE + f'  |> filter(fn: (r) => r.unit =~ /^${{unit:regex}}$/ and r.sensor =~ /{end}$/)\n  |> last()\n  |> group()\n  |> distinct(column: "unit")'


def chart(pid, title, repeat, cond, unit, y):
    q = BASE + f'  |> filter(fn: (r) => r.unit == "${{{repeat}}}" and {cond})\n  |> aggregateWindow(every: v.windowPeriod, fn: mean, createEmpty: true)'
    return {"id": pid, "type": "timeseries", "title": f"${repeat} – {title}", "datasource": ds, "repeat": repeat, "repeatDirection": "h",
            "maxPerRow": 1, "interval": "5s", "gridPos": {"h": 14, "w": 24, "x": 0, "y": y}, "targets": [{"refId": "A", "datasource": ds, "query": q}],
            "fieldConfig": {"defaults": {"unit": unit, "decimals": 2, "displayName": "${__field.labels.sensor}",
                                         "custom": {"lineWidth": 1, "spanNulls": 120000, "showPoints": "never"}}, "overrides": []},
            "options": {"legend": {"displayMode": "table", "placement": "bottom", "calcs": ["lastNotNull", "min", "max"]}}}


variables = [var("unit", "Unit", 'import "influxdata/influxdb/schema"\nschema.tagValues(bucket: "zmon", tag: "unit", predicate: (r) => r._measurement == "zmon", start: v.timeRangeStart, stop: v.timeRangeStop)'),
             var("unit_h", "Unit with humidity", has("-h"), 2), var("unit_p", "Unit with pressure", has("-p"), 2)]
dash = {"uid": "zmon-proto1", "title": "ZMON boards", "tags": ["zmon"], "timezone": "browser", "schemaVersion": 39,
        "refresh": "10s", "time": {"from": "now-1h", "to": "now"}, "templating": {"list": variables},
        "panels": [chart(2, "Temperature (°C)", "unit", "r.sensor !~ /-[hp]$/", "celsius", 0),
                   chart(3, "Humidity (%)", "unit_h", "r.sensor =~ /-h$/", "humidity", 14),
                   chart(4, "Pressure (hPa)", "unit_p", "r.sensor =~ /-p$/", "pressurehpa", 28)]}
st, r = call("POST", "/api/dashboards/db", {"dashboard": dash, "overwrite": True, "message": "no dots (2026-12-31)"})
print("dashboard", st, r.get("status", r.get("message", "")), r.get("url", ""))
sys.exit(0 if st == 200 else 1)
