import AppKit
import Accelerate
import CoreText

struct Frame: Decodable {
    let index: Int
    let file: String
    let text: [Label]
    let atmosphere: Atmosphere?
}

struct Atmosphere: Decodable {
    let file: String
    let pixelsWide: Int
    let pixelsHigh: Int
    let x: CGFloat
    let y: CGFloat
    let width: CGFloat
    let height: CGFloat
}

struct Label: Decodable {
    let value: String
    let x: CGFloat
    let y: CGFloat
    let size: CGFloat
    let fill: String
    let alignment: String
    let opacity: CGFloat
    let language: String?
}

let transparent = CommandLine.arguments.contains("--transparent")
let args = CommandLine.arguments.filter { $0 != "--transparent" }
let manifest = URL(fileURLWithPath: args[1])
let frames = try JSONDecoder().decode([Frame].self, from: Data(contentsOf: manifest))
let vectors = manifest.deletingLastPathComponent().appendingPathComponent("frames")
let fontURL = URL(fileURLWithPath: args[2])
guard let provider = CGDataProvider(url: fontURL as CFURL), let repo = CGFont(provider) else {
    fatalError("Cannot open \(fontURL.path)")
}
let probe = CTFontCreateWithGraphicsFont(repo, 32, nil, nil)
let family = CTFontCopyFamilyName(probe) as String
let style = CTFontCopyName(probe, kCTFontSubFamilyNameKey) as String? ?? ""
precondition(family == "Repo" && style == "Regular", "Expected Repo Regular, found \(family) \(style)")

let width = 3840
let height = 2160
let stride = width * 4
let rect = CGRect(x: 0, y: 0, width: width, height: height)
let colorSpace = CGColorSpace(name: CGColorSpace.sRGB)!
let layout = CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue
let pixels = CGContext(data: nil, width: width, height: height, bitsPerComponent: 8,
                       bytesPerRow: stride, space: colorSpace, bitmapInfo: layout)!
var fonts: [CGFloat: CTFont] = [:]
var chineseFonts: [CGFloat: CTFont] = [:]

func report(_ description: String) {
    FileHandle.standardError.write(Data((description + "\n").utf8))
}

func drawAtmosphere(_ layer: Atmosphere) {
    let url = vectors.appendingPathComponent(layer.file)
    guard let data = try? Data(contentsOf: url), data.count == layer.pixelsWide * layer.pixelsHigh * 4,
          let provider = CGDataProvider(data: data as CFData),
          let image = CGImage(width: layer.pixelsWide, height: layer.pixelsHigh,
                              bitsPerComponent: 8, bitsPerPixel: 32, bytesPerRow: layer.pixelsWide * 4,
                              space: colorSpace, bitmapInfo: CGBitmapInfo(rawValue: CGImageAlphaInfo.last.rawValue),
                              provider: provider, decode: nil, shouldInterpolate: true,
                              intent: .relativeColorimetric) else {
        fatalError("Cannot read atmosphere \(url.path)")
    }
    let position = CGRect(x: layer.x * 2, y: CGFloat(height) - (layer.y + layer.height) * 2,
                          width: layer.width * 2, height: layer.height * 2)
    pixels.interpolationQuality = .high
    pixels.draw(image, in: position)
}

func draw(_ frame: Frame) {
    guard let image = NSImage(contentsOf: vectors.appendingPathComponent(frame.file)) else {
        fatalError("Cannot open artwork \(frame.file)")
    }
    if transparent {
        pixels.clear(rect)
    } else {
        pixels.setFillColor(CGColor(srgbRed: 251/255, green: 251/255, blue: 250/255, alpha: 1))
        pixels.fill(rect)
    }
    if let atmosphere = frame.atmosphere {
        drawAtmosphere(atmosphere)
    }
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.current = NSGraphicsContext(cgContext: pixels, flipped: false)
    image.draw(in: rect)
    NSGraphicsContext.restoreGraphicsState()

    pixels.saveGState()
    pixels.textMatrix = .identity
    for label in frame.text {
        let size = label.size * 2
        let font: CTFont
        if label.language == "zh-Hans" {
            let name = "HiraginoSansGB-W3"
            font = chineseFonts[size] ?? CTFontCreateWithName(name as CFString, size, nil)
            precondition(CTFontCopyPostScriptName(font) as String == name, "Unable to load the Chinese typeface")
            chineseFonts[size] = font
        } else {
            font = fonts[size] ?? CTFontCreateWithGraphicsFont(repo, size, nil, nil)
            fonts[size] = font
        }
        let rgb = Int(label.fill.dropFirst(), radix: 16)!
        let color = CGColor(srgbRed: Double((rgb >> 16) & 255) / 255,
                            green: Double((rgb >> 8) & 255) / 255,
                            blue: Double(rgb & 255) / 255, alpha: label.opacity)
        let attributes: [NSAttributedString.Key: Any] = [
            NSAttributedString.Key(kCTFontAttributeName as String): font,
            NSAttributedString.Key(kCTForegroundColorAttributeName as String): color
        ]
        let line = CTLineCreateWithAttributedString(NSAttributedString(string: label.value, attributes: attributes))
        let bounds = CTLineGetBoundsWithOptions(line, .useGlyphPathBounds)
        let alignment: CGFloat
        switch label.alignment {
        case "right": alignment = bounds.maxX
        case "center": alignment = bounds.midX
        default: alignment = bounds.minX
        }
        pixels.textPosition = CGPoint(x: label.x * 2 - alignment, y: CGFloat(height) - label.y * 2)
        CTLineDraw(line, pixels)
    }
    pixels.restoreGState()
}

report("Using \(family) \(style) for all typography")
if args.count > 3 {
    let destination = URL(fileURLWithPath: args[3], isDirectory: true)
    try FileManager.default.createDirectory(at: destination, withIntermediateDirectories: true)
    for frame in frames {
        try autoreleasepool {
            draw(frame)
            let image = NSBitmapImageRep(cgImage: pixels.makeImage()!)
            let name = String(format: "frame-%04d.png", frame.index)
            try image.representation(using: .png, properties: [:])!.write(to: destination.appendingPathComponent(name))
        }
    }
} else {
    let output = FileHandle.standardOutput
    let count = stride * height
    let storage = transparent ? UnsafeMutableRawPointer.allocate(byteCount: count, alignment: 64) : pixels.data!
    defer { if transparent { storage.deallocate() } }
    var premultiplied = vImage_Buffer(data: pixels.data!, height: vImagePixelCount(height),
                                    width: vImagePixelCount(width), rowBytes: stride)
    var straight = vImage_Buffer(data: storage, height: vImagePixelCount(height),
                              width: vImagePixelCount(width), rowBytes: stride)
    let sample = Data(bytesNoCopy: storage, count: count, deallocator: .none)
    for (index, frame) in frames.enumerated() {
        autoreleasepool { draw(frame) }
        if transparent {
            let status = vImageUnpremultiplyData_RGBA8888(&premultiplied, &straight, vImage_Flags(kvImageNoFlags))
            precondition(status == kvImageNoError, "Failed to convert frame \(frame.index) to straight alpha")
        }
        try output.write(contentsOf: sample)
        if (index + 1).isMultiple(of: 96) {
            report("Rendered \(index + 1)/\(frames.count)")
        }
    }
}
