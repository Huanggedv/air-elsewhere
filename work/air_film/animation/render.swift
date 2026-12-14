import AppKit
import CoreText

struct Manifest: Decodable {
    let frames: [Int]
    let assets: [Frame]
}

struct Frame: Decodable {
    let file: String
    let labels: [Label]
    let titleOpacity: CGFloat
    let title: String
}

struct Label: Decodable {
    let x: CGFloat
    let y: CGFloat
    let right: Bool
    let text: String
    let color: String
    let opacity: CGFloat
}

let args = CommandLine.arguments
let manifestURL = URL(fileURLWithPath: args[1])
let manifest = try JSONDecoder().decode(Manifest.self, from: Data(contentsOf: manifestURL))
let vectorFolder = manifestURL.deletingLastPathComponent().appendingPathComponent("vectors")
let fontURL = URL(fileURLWithPath: args[2])
guard let provider = CGDataProvider(url: fontURL as CFURL),
      let repo = CGFont(provider),
      let fontName = repo.postScriptName,
      (fontName as String).hasPrefix("Repo") else {
    fatalError("Unable to load Repo font from \(fontURL.path)")
}

let width = 3840
let height = 2160
let stride = width * 4
let colorSpace = CGColorSpace(name: CGColorSpace.sRGB)!
let bitmapInfo = CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue
let pixels = CGContext(data: nil, width: width, height: height, bitsPerComponent: 8,
                       bytesPerRow: stride, space: colorSpace, bitmapInfo: bitmapInfo)!
let artwork = NSRect(x: 240, y: 72, width: 3360, height: 2016)
let scale = artwork.width / 1500
let partFont = CTFontCreateWithGraphicsFont(repo, 42, nil, nil)
let viewFont = CTFontCreateWithGraphicsFont(repo, 54, nil, nil)

func report(_ message: String) {
    FileHandle.standardError.write(Data((message + "\n").utf8))
}

func color(_ hex: String) -> CGColor {
    let hex = String(hex.dropFirst())
    let expanded = hex.count == 3 ? hex.map { String(repeating: String($0), count: 2) }.joined() : hex
    let rgb = UInt32(expanded, radix: 16)!
    return CGColor(srgbRed: Double((rgb >> 16) & 255) / 255,
                   green: Double((rgb >> 8) & 255) / 255,
                   blue: Double(rgb & 255) / 255, alpha: 1)
}

func drawText(_ text: String, using font: CTFont, color: CGColor, rightAligned: Bool,
              x: CGFloat, y: CGFloat) {
    let attributes: [NSAttributedString.Key: Any] = [
        NSAttributedString.Key(kCTFontAttributeName as String): font,
        NSAttributedString.Key(kCTForegroundColorAttributeName as String): color
    ]
    let line = CTLineCreateWithAttributedString(NSAttributedString(string: text, attributes: attributes))
    let textWidth = CTLineGetTypographicBounds(line, nil, nil, nil)
    pixels.textPosition = CGPoint(x: rightAligned ? x - textWidth : x, y: y)
    CTLineDraw(line, pixels)
}

func draw(_ frame: Frame) {
    let url = vectorFolder.appendingPathComponent(frame.file)
    guard let image = NSImage(contentsOf: url) else {
        fatalError("Unable to open \(url.path)")
    }
    pixels.setFillColor(CGColor.white)
    pixels.fill(CGRect(x: 0, y: 0, width: width, height: height))
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(cgContext: pixels, flipped: false)
    image.draw(in: artwork)
    NSGraphicsContext.restoreGraphicsState()

    pixels.saveGState()
    pixels.textMatrix = .identity
    for label in frame.labels {
        let x = artwork.minX + label.x * scale
        let y = artwork.maxY - label.y * scale
        pixels.setAlpha(label.opacity)
        drawText(label.text, using: partFont, color: color(label.color),
                 rightAligned: label.right, x: x, y: y)
    }
    if frame.titleOpacity > 0 {
        pixels.setAlpha(frame.titleOpacity)
        drawText(frame.title, using: viewFont, color: color("#686868"),
                 rightAligned: false, x: artwork.minX, y: 152)
    }
    pixels.restoreGState()
}

report("Using \(fontName) for part labels and view names")
if args.count > 3 {
    let previewFolder = URL(fileURLWithPath: args[3], isDirectory: true)
    try FileManager.default.createDirectory(at: previewFolder, withIntermediateDirectories: true)
    for index in args.dropFirst(4).map({ Int($0)! }) {
        try autoreleasepool {
            draw(manifest.assets[manifest.frames[index]])
            let image = NSBitmapImageRep(cgImage: pixels.makeImage()!)
            let url = previewFolder.appendingPathComponent("preview-\(index).png")
            try image.representation(using: .png, properties: [:])!.write(to: url)
        }
    }
} else {
    let sample = Data(bytesNoCopy: pixels.data!, count: stride * height, deallocator: .none)
    var previous = -1
    let output = FileHandle.standardOutput
    for (index, frame) in manifest.frames.enumerated() {
        if frame != previous {
            autoreleasepool { draw(manifest.assets[frame]) }
            previous = frame
        }
        try output.write(contentsOf: sample)
        if (index + 1).isMultiple(of: 96) {
            report("Rendered \(index + 1)/\(manifest.frames.count)")
        }
    }
}
