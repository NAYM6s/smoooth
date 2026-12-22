// Exercise the generated script with representative subscriptions, including fallback cases.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const script = fs.readFileSync(0, "utf8");
const run = vm.runInNewContext(script + "\nmain", Object.create(null), { timeout: 2000 });
const node = name => ({ name, type: "trojan", server: "example.org", "skip-cert-verify": false });

function transform(proxies, providers, expected = proxies) {
  const input = { proxies, "proxy-providers": providers };
  const before = JSON.stringify(input);
  const out = run(input);
  assert.equal(JSON.stringify(input), before, "original subscription mutated");
  assert.equal(JSON.stringify(out.proxies), JSON.stringify(expected), "unexpected node changes");
  assert.equal(out["proxy-providers"], providers);
  return out;
}

function check(proxies, expected) {
  const out = transform(proxies, undefined, expected);
  const groups = out["proxy-groups"];
  const names = new Set(groups.map(g => g.name));
  assert.equal(names.size, groups.length, "duplicate group");
  const targets = new Set(["DIRECT", "REJECT", ...names, ...(proxies || []).filter(Boolean).map(n => n.name)]);
  for (const g of groups) {
    if (g.type === "url-test") assert.equal(g.interval, g.hidden ? 900 : 600);
    assert(g.proxies && g.proxies.length, "empty group " + g.name);
    assert.equal(new Set(g.proxies).size, g.proxies.length, "duplicate member " + g.name);
    for (const member of g.proxies) {
      assert(targets.has(member) && member !== g.name, "invalid target in " + g.name);
    }
  }
  return out;
}

const full = check(["HK", "US-Home [10.0][限速]", "Taiwan", "SG", "Japan", "Korea", "London"].map(node));
assert(!("inet4-address" in full.tun) && !("auto-redirect" in full.tun));
assert.equal(full.tun.stack, "gvisor");
assert.equal(full.tun.mtu, 1280);
assert.equal(full.tun["disable-icmp-forwarding"], true);
const partial = check([
  node("剩余流量 100GB"), node("HK"), node("HK"), node("US-Home [10.0][限速]"),
  { ...node("日本"), server: "relay.gomiedns.com" }, { name: "Korea", type: "direct" },
  node(""), node("手动切换"), null,
]);
const group = (out, name) => out["proxy-groups"].find(g => g.name === name);
const appOrder = ["🇺🇲 美国节点", "🇭🇰 香港节点", "🇸🇬 狮城节点", "🇹🇼 台湾节点",
  "🇯🇵 日本节点", "🇰🇷 韩国节点", "节点选择", "手动切换"];
function checkAppOrder(out) {
  const available = appOrder.filter(name => group(out, name));
  for (const name of ["Google Gemini", "Claude", "OpenAI", "AI平台", "Telegram", "Twitter", "Whatsapp", "油管视频"]) {
    assert.deepEqual(Array.from(group(out, name).proxies), available, name);
  }
  const withOther = group(out, "🌍 其他地区") ? [...available, "🌍 其他地区"] : available;
  for (const name of ["国外媒体", "谷歌FCM"]) {
    assert.deepEqual(Array.from(group(out, name).proxies), withOther, name);
  }
}
for (const out of [full, partial, check(["Taiwan", "SG", "HK"].map(node)), check(["Japan", "Taiwan"].map(node))]) {
  checkAppOrder(out);
}
assert(!group(partial, "🇰🇷 韩国节点"));
assert(!group(partial, "🌍 其他地区"));
assert.equal(group(partial, "🇺🇲 美国节点").proxies[0], "US-Home [10.0][限速]");
assert.equal(group(partial, "手动切换").proxies.join(","), "HK,US-Home [10.0][限速],日本");
for (const name of ["自动选择", "DNS 自动选择"]) {
  const g = group(check([node("德国")]), name);
  assert.equal(g.proxies[0], "德国");
  assert.equal(g.type, "url-test");
  assert.equal(g.timeout, 5000);
}
for (const empty of [
  undefined, [], [node("订阅到期")], [null, node(" "), {name: "HK"}, {name: "US", type: 0}],
  ["DIRECT", "REJECT", "PASS", "COMPATIBLE", "GLOBAL", "节点选择", "DNS 自动选择"].map(node),
  ["Direct", "pass", "reject", " "].map(type => ({name: "HK", type})),
]) {
  const out = check(empty);
  const direct = ["香港银行", "微软服务", "苹果服务", "软件分流", "国内媒体", "China Max", "局域网"];
  for (const g of out["proxy-groups"]) {
    if (direct.includes(g.name)) {
      assert.equal(g.proxies[0], "DIRECT", g.name);
    } else if (["广告拦截", "应用净化"].includes(g.name)) {
      assert.equal(g.proxies.join(","), "REJECT,DIRECT", g.name);
    } else {
      assert.equal(g.proxies.join(","), "REJECT", g.name);
      assert.equal(g.type, "select");
      assert(!g.url && !g.interval && !g["include-all-proxies"]);
    }
  }
  for (const name of ["节点选择", "自动选择", "手动切换", "DNS 自动选择", "OpenAI", "IP检测", "漏网之鱼"]) {
    assert(group(out, name), "missing " + name);
  }
  assert(group(out, "DNS 自动选择").hidden);
}
const anytls = { ...node("HK"), type: "AnyTLS", sni: "example.org", udp: true, alpn: ["h2"] };
const vless = { ...node("US"), type: "vless", xudp: true, "packet-encoding": "xudp" };
const mixed = [{ ...anytls, xudp: false }, vless, { ...anytls, name: "SG", type: "anytls", xudp: true }];
const cleaned = [anytls, vless, { ...anytls, name: "SG", type: "anytls" }];
assert.equal(group(check(mixed, cleaned), "手动切换").proxies.join(","), "HK,US,SG");
for (const proxies of [undefined, [node("HK")], mixed]) {
  const providers = { remote: { type: "file", path: "test.yaml" } };
  const out = transform(proxies, providers, proxies === mixed ? cleaned : proxies);
  checkAppOrder(out);
  for (const g of out["proxy-groups"]) {
    assert.equal(g["empty-fallback"], g["include-all-providers"] ? "REJECT" : undefined, g.name);
  }
  for (const name of ["自动选择", "手动切换", "DNS 自动选择", "🇺🇲 美国节点"]) {
    const g = group(out, name);
    assert(g["include-all-providers"] && g["include-all-proxies"]);
    assert(g["exclude-filter"] && !g.proxies, "must not force a DIRECT fallback");
  }
}
process.stdout.write(JSON.stringify(full));
