// Original SafeReport mark: a document inside a protective shield.
import Foundation
import CoreGraphics
import ImageIO
import UniformTypeIdentifiers

guard CommandLine.arguments.count == 2,
      let c=CGContext(data:nil,width:1024,height:1024,bitsPerComponent:8,bytesPerRow:0,
                      space:CGColorSpace(name:CGColorSpace.sRGB)!,bitmapInfo:CGImageAlphaInfo.premultipliedLast.rawValue) else { exit(1) }
func color(_ r:CGFloat,_ g:CGFloat,_ b:CGFloat,_ a:CGFloat=1)->CGColor {CGColor(red:r,green:g,blue:b,alpha:a)}
func rect(_ x:CGFloat,_ y:CGFloat,_ w:CGFloat,_ h:CGFloat,_ radius:CGFloat,_ fill:CGColor){
    c.setFillColor(fill);c.addPath(CGPath(roundedRect:CGRect(x:x,y:y,width:w,height:h),cornerWidth:radius,cornerHeight:radius,transform:nil));c.fillPath()
}
rect(55,55,914,914,212,color(0.055,0.22,0.19))
rect(76,76,872,872,195,color(0.075,0.33,0.28))
// White report, folded corner.
let paper=CGMutablePath()
paper.move(to:CGPoint(x:280,y:265));paper.addQuadCurve(to:CGPoint(x:245,y:300),control:CGPoint(x:245,y:265))
paper.addLine(to:CGPoint(x:245,y:755));paper.addQuadCurve(to:CGPoint(x:280,y:790),control:CGPoint(x:245,y:790))
paper.addLine(to:CGPoint(x:590,y:790));paper.addLine(to:CGPoint(x:720,y:660));paper.addLine(to:CGPoint(x:720,y:300))
paper.addQuadCurve(to:CGPoint(x:685,y:265),control:CGPoint(x:720,y:265));paper.closeSubpath()
c.setFillColor(color(0.93,0.98,0.95));c.addPath(paper);c.fillPath()
let fold=CGMutablePath();fold.move(to:CGPoint(x:590,y:790));fold.addLine(to:CGPoint(x:590,y:660));fold.addLine(to:CGPoint(x:720,y:660));fold.closeSubpath()
c.setFillColor(color(0.68,0.82,0.75));c.addPath(fold);c.fillPath()
for (y,w) in [(635.0,190.0),(565.0,300.0),(495.0,250.0)] {rect(310,CGFloat(y),CGFloat(w),22,11,color(0.26,0.45,0.40))}
let shield=CGMutablePath();shield.move(to:CGPoint(x:675,y:540));shield.addCurve(to:CGPoint(x:840,y:490),control1:CGPoint(x:725,y:505),control2:CGPoint(x:790,y:490));shield.addLine(to:CGPoint(x:840,y:360));shield.addCurve(to:CGPoint(x:675,y:172),control1:CGPoint(x:830,y:282),control2:CGPoint(x:760,y:215));shield.addCurve(to:CGPoint(x:510,y:360),control1:CGPoint(x:590,y:215),control2:CGPoint(x:520,y:282));shield.addLine(to:CGPoint(x:510,y:490));shield.addCurve(to:CGPoint(x:675,y:540),control1:CGPoint(x:560,y:490),control2:CGPoint(x:625,y:505));shield.closeSubpath()
c.setFillColor(color(0.36,0.74,0.57));c.addPath(shield);c.fillPath()
c.setStrokeColor(color(0.055,0.22,0.19));c.setLineWidth(18);c.addPath(shield);c.strokePath()
c.setStrokeColor(color(0.055,0.22,0.19));c.setLineWidth(34);c.setLineCap(.round);c.setLineJoin(.round)
c.move(to:CGPoint(x:598,y:356));c.addLine(to:CGPoint(x:653,y:301));c.addLine(to:CGPoint(x:755,y:414));c.strokePath()
guard let image=c.makeImage(),
      let dest=CGImageDestinationCreateWithURL(URL(fileURLWithPath:CommandLine.arguments[1]) as CFURL,UTType.png.identifier as CFString,1,nil) else{exit(1)}
CGImageDestinationAddImage(dest,image,nil)
if !CGImageDestinationFinalize(dest){exit(1)}
