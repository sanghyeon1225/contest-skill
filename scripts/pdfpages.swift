// PDF의 모든 쪽을 PNG로 저장한다. 채운 양식의 모양을 쪽마다 눈으로 확인할 때 쓴다.
// 사용법: swift pdfpages.swift <입력.pdf> <출력 폴더> [가로 픽셀, 기본 1400]
import AppKit
import PDFKit

let a = CommandLine.arguments
guard a.count >= 3, let d = PDFDocument(url: URL(fileURLWithPath: a[1])) else {
    print("사용법: swift pdfpages.swift <입력.pdf> <출력 폴더> [가로 픽셀]")
    exit(1)
}
let w = a.count > 3 ? Int(a[3]) ?? 1400 : 1400
try! FileManager.default.createDirectory(atPath: a[2], withIntermediateDirectories: true)
for i in 0..<d.pageCount {
    let p = d.page(at: i)!
    let b = p.bounds(for: .mediaBox)
    let h = Int(CGFloat(w) * b.height / b.width)
    let rep = NSBitmapImageRep(bitmapDataPlanes: nil, pixelsWide: w, pixelsHigh: h, bitsPerSample: 8,
                               samplesPerPixel: 4, hasAlpha: true, isPlanar: false,
                               colorSpaceName: .deviceRGB, bytesPerRow: 0, bitsPerPixel: 0)!
    let g = NSGraphicsContext(bitmapImageRep: rep)!
    g.cgContext.setFillColor(CGColor.white)
    g.cgContext.fill(CGRect(x: 0, y: 0, width: w, height: h))
    g.cgContext.scaleBy(x: CGFloat(w) / b.width, y: CGFloat(h) / b.height)
    g.cgContext.translateBy(x: -b.minX, y: -b.minY)
    p.draw(with: .mediaBox, to: g.cgContext)
    let out = String(format: "%@/p%02d.png", a[2], i + 1)
    try! rep.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: out))
}
print("pages", d.pageCount)
