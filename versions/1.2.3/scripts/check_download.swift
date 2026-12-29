// Compare the reviewed upstream expressions with the ones shipped in Surge.
// Run after building, from the active version directory. No network or client required.
import Dispatch
import Foundation

typealias Regex = NSRegularExpression

func fail(_ message: String) -> Never {
    FileHandle.standardError.write(Data("[FAIL] \(message)\n".utf8))
    exit(1)
}

func expressions(_ path: String, policy: String = "") throws -> [String] {
    let lines = try String(contentsOfFile: path, encoding: .utf8)
    let prefix = "URL-REGEX,"
    let result = lines.split(whereSeparator: \.isNewline).compactMap { row -> String? in
        let rule = row.trimmingCharacters(in: .whitespaces)
        guard rule.hasPrefix(prefix), policy.isEmpty || rule.hasSuffix(policy) else { return nil }
        return String(rule.dropFirst(prefix.count).dropLast(policy.count))
    }
    guard result.count == 7 else { fail("Expected 7 download URL expressions in \(path)") }
    return result
}

// Surge consumes a boolean match. The optimized search may return a shorter span.
func compare(_ old: [Regex], _ new: [Regex], _ changed: [Int]) -> Int {
    let prefixes = [
        "", "a", ".", "..", "ab", "a.", "a\nb.", "/", "http://", "http://a.", "https://0-",
        "http://search.example.org/?next=", "http://中文.", "💡.", "A\r\n", "A\n.",
        "http://1.2.3.4/?", "http://host.example/🍀"
    ]
    let terms = [
        "360", "so", "qihoo", "360safe", "qhimg", "360totalsecurity", "yunpan", "361", "other",
        "TORRENT", "torrent", "Xunlei", "tracker", "info_hash", "announce.php?passkey=",
        "announce.phppasskey=", "magnet:", "ed2k", "get_peers", "bt_key", "peer_id=",
        "find_node", "BitTorrent", ""
    ]
    let suffixes = [
        ".cn", ".com", ".net", "com", "Xcom", ".com.cn?q=test", ".COM", ".com/path/360.cn",
        "", "/index.html", "\n.com"
    ]
    var count = 0
    for prefix in prefixes {
        for term in terms {
            for suffix in suffixes {
                let text = prefix + term + suffix
                let range = NSRange(location: 0, length: text.utf16.count)
                for i in changed {
                    let expected = old[i].firstMatch(in: text, options: [], range: range) != nil
                    let actual = new[i].firstMatch(in: text, options: [], range: range) != nil
                    if actual != expected {
                        fail("Download expression \(i + 1) changed a match on \(text.debugDescription)")
                    }
                    count += 1
                }
            }
        }
    }
    return count
}

// Measure each expression and the entire scan, keeping compilation outside the timer.
func medians(_ group: [Regex]) -> [Double] {
    let prefix = "http://example.org/search?q="
    let text = prefix + String(repeating: "a", count: 2048 - prefix.count)
    let range = NSRange(location: 0, length: text.utf16.count)
    var samples = Array(repeating: [Double](), count: group.count + 1)
    for _ in 0..<5 {
        let start = DispatchTime.now().uptimeNanoseconds
        for (i, regex) in group.enumerated() {
            let t = DispatchTime.now().uptimeNanoseconds
            guard regex.firstMatch(in: text, options: [], range: range) == nil else {
                fail("Download expression \(i + 1) matched the negative control")
            }
            samples[i].append(Double(DispatchTime.now().uptimeNanoseconds - t) / 1e6)
        }
        samples[group.count].append(Double(DispatchTime.now().uptimeNanoseconds - start) / 1e6)
    }
    return samples.map { $0.sorted()[$0.count / 2] }
}

func run() throws {
    let args = CommandLine.arguments
    guard args.count == 1 || args.count == 3 else {
        fail("Usage: swift scripts/check_download.swift [Download.list Surge.conf]")
    }
    let version = URL(fileURLWithPath: FileManager.default.currentDirectoryPath).lastPathComponent
    let before = try expressions(args.count == 3 ? args[1] : "sources/Download.list")
    let after = try expressions(args.count == 3 ? args[2] : "Surge/Smoooth\(version).conf",
                                policy: ",软件分流")
    let changed = before.indices.filter { before[$0] != after[$0] }
    guard changed == [2, 3, 5] else { fail("Expected only the two 360 and one BT expressions to change") }

    var comparisons = 0
    for options in [Regex.Options(), .caseInsensitive] {
        let old = try before.map { try Regex(pattern: $0, options: options) }
        let new = try after.map { try Regex(pattern: $0, options: options) }
        comparisons += compare(old, new, changed)
        let baseline = medians(old)
        let candidate = medians(new)
        let mode = options.isEmpty ? "case-sensitive" : "case-insensitive"
        print(String(format: "2048-character miss (\(mode)), median %.3f ms -> %.3f ms",
                     baseline[old.count], candidate[new.count]))
        // Use the same machine and run for both sides. Leave ample margin for CI variance.
        for i in changed + [old.count] {
            let label = i == old.count ? "whole group" : "expression \(i + 1)"
            if candidate[i] * 4 > baseline[i] || baseline[i] == 0 {
                fail("Download \(label) did not reach a 4x speedup (\(mode))")
            }
        }
    }
    print("Download regex checks passed. \(comparisons) matching decisions verified.")
}

do {
    try run()
} catch {
    fail("Download regex check failed. \(error)")
}
