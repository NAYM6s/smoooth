// Exercise the generated script with representative subscriptions, including fallback cases.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");
const script = fs.readFileSync(0, "utf8");
const run = vm.runInNewContext(script + "\nmain", Object.create(null), { timeout: 2000 });
const node = name => ({ name, type: "trojan", server: "example.org", "skip-cert-verify": false });

function check(proxies) {
  const before = JSON.stringify(proxies);
  const out = run({ proxies });
  assert.equal(JSON.stringify(out.proxies), before, "subscription changed");
  const groups = out["proxy-groups"];
  const names = new Set(groups.map(g => g.name));
  assert.equal(names.size, groups.length, "duplicate group");
  const targets = new Set(["DIRECT", "REJECT", ...names, ...(proxies || []).filter(Boolean).map(n => n.name)]);
  for (const g of groups) {
    assert(g.proxies && g.proxies.length, "empty group " + g.name);
    assert.equal(new Set(g.proxies).size, g.proxies.length, "duplicate member " + g.name);
    for (const member of g.proxies) {
      assert(targets.has(member) && member !== g.name, "invalid target in " + g.name);
    }
  }
  return out;
}

const full = check(["HK", "US-Home [10.0][限速]", "Taiwan", "SG", "Japan", "Korea", "London"].map(node));
const partial = check([
  node("剩余流量 100GB"), node("HK"), node("HK"), node("US-Home [10.0][限速]"),
  { ...node("日本"), server: "relay.gomiedns.com" }, { name: "Korea", type: "direct" },
  node(""), node("手动切换"), null,
]);
const group = (out, name) => out["proxy-groups"].find(g => g.name === name);
assert(!group(partial, "🇰🇷 韩国节点"));
assert(!group(partial, "🌍 其他地区"));
assert.equal(group(partial, "🇺🇲 美国节点").proxies[0], "US-Home [10.0][限速]");
assert.equal(group(partial, "手动切换").proxies.join(","), "HK,US-Home [10.0][限速],日本");
assert.equal(group(check([node("德国")]), "自动选择").proxies[0], "德国");
for (const empty of [undefined, [], [node("订阅到期")]]) {
  const out = check(empty);
  for (const name of ["手动切换", "自动选择", "DNS 自动选择"]) {
    assert.equal(group(out, name).proxies.join(","), "DIRECT");
  }
}
for (const proxies of [undefined, [node("HK")]]) {
  const providers = { remote: { type: "file", path: "test.yaml" } };
  const out = run({ proxies, "proxy-providers": providers });
  assert.equal(out["proxy-providers"], providers);
  for (const name of ["自动选择", "手动切换", "DNS 自动选择", "🇺🇲 美国节点"]) {
    const g = group(out, name);
    assert(g["include-all-providers"] && g["include-all-proxies"]);
    assert(g["exclude-filter"] && !g.proxies, "must not force a DIRECT fallback");
  }
}
process.stdout.write(JSON.stringify(full));
