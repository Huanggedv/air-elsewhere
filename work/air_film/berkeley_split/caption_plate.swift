import AppKit
import CoreText

let arguments = CommandLine.arguments
let width = 3840
let height = 2160
let bitmap = CGContext(
    data: nil, width: width, height: height, bitsPerComponent: 8,
    bytesPerRow: width * 4, space: CGColorSpace(name: CGColorSpace.sRGB)!,
    bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue
)!
bitmap.setFillColor(CGColor(srgbRed: 0, green: 0, blue: 0, alpha: 1))
bitmap.fill(CGRect(x: 0, y: 0, width: width, height: height))
bitmap.textMatrix = .identity

let fontURL = FileManager.default.homeDirectoryForCurrentUser
    .appendingPathComponent("Library/Fonts/Repo.otf")
let fontFile = CGFont(CGDataProvider(url: fontURL as CFURL)!)!
let repo = CTFontCreateWithGraphicsFont(fontFile, 72, nil, nil)
precondition(CTFontCopyFamilyName(repo) as String == "Repo")
precondition(CTFontCopyName(repo, kCTFontStyleNameKey) as String? == "Regular")

func draw(_ caption: String, x: CGFloat, baseline: CGFloat, size: CGFloat, tone: CGFloat, tracking: CGFloat) {
    let attributes: [NSAttributedString.Key: Any] = [
        NSAttributedString.Key(kCTFontAttributeName as String): CTFontCreateWithGraphicsFont(fontFile, size, nil, nil),
        NSAttributedString.Key(kCTForegroundColorAttributeName as String): CGColor(
            srgbRed: tone, green: tone, blue: tone, alpha: 1
        ),
        .kern: tracking
    ]
    let line = CTLineCreateWithAttributedString(NSAttributedString(string: caption, attributes: attributes))
    let bounds = CTLineGetBoundsWithOptions(line, .useGlyphPathBounds)
    bitmap.textPosition = CGPoint(x: x - bounds.minX, y: CGFloat(height) - baseline)
    CTLineDraw(line, bitmap)
}

draw("BERKELEY, CA", x: 144, baseline: 228, size: 38, tone: 0.66, tracking: 5.5)
draw(arguments[1], x: 144, baseline: 1802, size: 72, tone: 0.96, tracking: 0)
draw(arguments[2], x: 1940, baseline: 1802, size: 72, tone: 0.96, tracking: 0)

let image = NSBitmapImageRep(cgImage: bitmap.makeImage()!)
try image.representation(using: .png, properties: [:])!.write(to: URL(fileURLWithPath: arguments[3]))
