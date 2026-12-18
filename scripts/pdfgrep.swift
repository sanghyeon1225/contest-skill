// PDF에서 낱말을 찾아 쪽 번호와 앞뒤 글을 보여 준다. 낱말을 주지 않으면 쪽 수와 전체 글을 출력한다.
// 사용법: swift pdfgrep.swift <입력.pdf> [찾을 낱말]
import PDFKit

let a = CommandLine.arguments
guard a.count >= 2, let d = PDFDocument(url: URL(fileURLWithPath: a[1])) else {
    print("사용법: swift pdfgrep.swift <입력.pdf> [찾을 낱말]")
    exit(1)
}
print("pages", d.pageCount)
for i in 0..<d.pageCount {
    guard let t = d.page(at: i)?.string else { continue }
    guard a.count > 2 else { print("--- p\(i + 1)\n\(t)"); continue }
    var from = t.startIndex
    while let r = t.range(of: a[2], range: from..<t.endIndex) {
        let s = t.index(r.lowerBound, offsetBy: -150, limitedBy: t.startIndex) ?? t.startIndex
        let e = t.index(r.upperBound, offsetBy: 300, limitedBy: t.endIndex) ?? t.endIndex
        print("p\(i + 1):", t[s..<e].replacingOccurrences(of: "\n", with: " "), "\n---")
        from = r.upperBound
    }
}
