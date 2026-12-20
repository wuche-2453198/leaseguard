import CoreGraphics
import CryptoKit
import Foundation
import ImageIO

let raw = FileHandle.standardInput.readDataToEndOfFile()
let hash = SHA256.hash(data: raw).map { String(format: "%02x", $0) }.joined()
guard hash == "5be5c6168403f05e08758b602020077ce8e16014f6f5eadb66e544ed76b15627",
  let src = CGImageSourceCreateWithData(raw as CFData, nil),
  let img = CGImageSourceCreateImageAtIndex(src, 0, nil), img.width == 3024, img.height == 4032
else { exit(2) }
let out = CGContext(
  data: nil, width: 3024, height: 4032, bitsPerComponent: 8, bytesPerRow: 0,
  space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.noneSkipLast.rawValue)!
let frame = CGRect(x: 0, y: 0, width: 3024, height: 4032)
out.setFillColor(gray: 1, alpha: 1)
out.fill(frame)
func reveal(_ x: Int, _ y: Int, _ w: Int, _ h: Int) {
  out.saveGState()
  out.clip(to: CGRect(x: x, y: 4032 - y - h, width: w, height: h))
  out.draw(img, in: frame)
  out.restoreGState()
}
reveal(1190, 144, 830, 100)
reveal(510, 677, 2280, 1386)
let target = URL(fileURLWithPath: CommandLine.arguments[1])
let dest = CGImageDestinationCreateWithURL(target as CFURL, "public.png" as CFString, 1, nil)!
CGImageDestinationAddImage(dest, out.makeImage()!, nil)
guard CGImageDestinationFinalize(dest) else { exit(3) }
