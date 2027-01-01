// Desenha as páginas pelo PDFKit, o motor do iPhone e do Mac.
// uso: quartz <saída> <largura> <altura> <máximo de páginas> < lista de "id\tcaminho"
import CoreGraphics
import Foundation
import PDFKit

let a = CommandLine.arguments
let saida = a[1], largura = Int(a[2])!, altura = Int(a[3])!, maximo = Int(a[4])!
while let linha = readLine() {
    let partes = linha.components(separatedBy: "\t")
    var resposta: [String: Any] = ["abre": false, "paginas": 0]
    autoreleasepool {
        if let d = PDFDocument(url: URL(fileURLWithPath: partes[1])) {
            resposta = ["abre": !d.isLocked, "senha": d.isLocked, "paginas": d.pageCount]
            var tudo = Data()
            for i in 0..<min(d.isLocked ? 0 : d.pageCount, maximo) {
                var bruto = [UInt8](repeating: 255, count: largura * altura)
                let c = CGContext(
                    data: &bruto, width: largura, height: altura, bitsPerComponent: 8,
                    bytesPerRow: largura, space: CGColorSpaceCreateDeviceGray(),
                    bitmapInfo: CGImageAlphaInfo.none.rawValue)!
                if let p = d.page(at: i) {
                    let r = p.bounds(for: .cropBox)
                    c.scaleBy(x: CGFloat(largura) / r.width, y: CGFloat(altura) / r.height)
                    c.translateBy(x: -r.minX, y: -r.minY)
                    if let q = p.pageRef { c.drawPDFPage(q) }
                }
                tudo.append(contentsOf: bruto)
            }
            try? tudo.write(to: URL(fileURLWithPath: "\(saida)/\(partes[0]).bin"))
        }
    }
    let j = try! JSONSerialization.data(withJSONObject: resposta)
    print("\(partes[0])\t\(String(data: j, encoding: .utf8)!)")
}
