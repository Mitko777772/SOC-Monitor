var p = JSON.parse(value);
function req(method, url, body, hdr) {
    var r = new HttpRequest();
    for (var i = 0; i < hdr.length; i++) r.addHeader(hdr[i]);
    var res = method === 'POST' ? r.post(url, body) : r.get(url);
    if (r.getStatus() !== 200) throw 'HTTP ' + r.getStatus() + ' ' + url;
    return res;
}
var tok = JSON.parse(req('POST', p.base + '/oauth/token', 'grant_type=client_credentials',
    ['Authorization: Basic ' + btoa(p.cid + ':' + p.secret), 'Content-Type: application/x-www-form-urlencoded'])).access_token;
var H = ['Authorization: Bearer ' + tok, 'Content-Type: application/json'];
var map = JSON.parse(req('GET', p.mapurl, null, [])).lines;
var tel = JSON.parse(req('POST', p.base + '/telemetry/query', '{"includeUserTerminals":true}', H)).content.userTerminals || {};
var us = JSON.parse(req('POST', p.base + '/data-usage/query?page=0&limit=250', '{"previousBillingCycles":0,"activeServiceLinesOnly":true}', H)).content.results || [];
var now = Date.now(), gb = {};
for (var i = 0; i < us.length; i++) {
    var cs = us[i].billingCycles || [], c = cs[cs.length - 1];
    for (var j = 0; j < cs.length; j++) {
        if (Date.parse(cs[j].startDate) <= now && now < Date.parse(cs[j].endDate)) c = cs[j];
    }
    if (c) gb[us[i].serviceLineNumber] = (c.totalPriorityGB || 0) + (c.totalStandardGB || 0);
}
var tot = {on: 0, off: 0, al: 0, down: 0, up: 0, lat: 0, gb: 0, quota: 0, pct: 0}, latn = 0, ships = [];
for (var sl in map) {
    var m = map[sl], t = tel[m.ut];
    var age = t && t.timestamp ? Math.round((now - Date.parse(t.timestamp)) / 1000) : 999999999;
    var on = (t && age >= 0 && age <= 600) ? 1 : 0;
    var al = 0;
    if (t && t.activeAlerts) {
        if (Object.prototype.toString.call(t.activeAlerts) === '[object Array]') al = t.activeAlerts.length;
        else if (typeof t.activeAlerts === 'string') al = t.activeAlerts.split(/[|,]/).filter(function (x) { return x.trim(); }).length;
    }
    var g = Math.round((gb[sl] || 0) * 100) / 100;
    var pct = m.limit > 0 ? Math.round(g / m.limit * 100) : 0;
    if (on) {
        tot.on++;
        tot.down += t.downlinkThroughputMbps || 0;
        tot.up += t.uplinkThroughputMbps || 0;
        if (t.popPingLatencyMsAvg > 0) { tot.lat += t.popPingLatencyMsAvg; latn++; }
    } else tot.off++;
    if (al > 0) tot.al++;
    tot.gb += g; tot.quota += m.limit;
    ships.push({sl: sl, ship: m.ship, on: on, age: age, gb: g, pct: pct, al: al});
}
tot.down = Math.round(tot.down * 10) / 10;
tot.up = Math.round(tot.up * 10) / 10;
tot.lat = latn ? Math.round(tot.lat / latn) : 0;
tot.pct = tot.quota > 0 ? Math.round(tot.gb / tot.quota * 100) : 0;
tot.gb = Math.round(tot.gb);
return JSON.stringify({fleet: tot, ships: ships});
