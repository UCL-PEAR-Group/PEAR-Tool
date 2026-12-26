import QtQuick

// Small line icons stay independent of the desktop's installed symbol fonts.
Canvas {
    id: glyph
    required property string name
    property color ink: "#164358"
    implicitWidth: 20
    implicitHeight: 20
    onInkChanged: requestPaint()
    onNameChanged: requestPaint()
    onPaint: {
        const g = getContext("2d")
        g.reset()
        g.scale(width/24,height/24)
        g.lineWidth=1.8; g.strokeStyle=ink; g.fillStyle=ink; g.lineJoin="round"; g.lineCap="round"
        function line(...a) {
            g.beginPath(); g.moveTo(a[0],a[1])
            for (let i=2;i<a.length;i+=2) g.lineTo(a[i],a[i+1])
            g.stroke()
        }
        function dot(x,y) { g.beginPath(); g.arc(x,y,2.3,0,Math.PI*2); g.stroke() }
        switch (name) {
        case "assembly": line(12,2,22,7,22,17,12,22,2,17,2,7,12,2); line(2,7,12,12,22,7); line(12,12,12,22); break
        case "manufacture":
            line(8,2,16,2,16,8,14,11,10,11,8,8,8,2)
            line(12,11,12,16); line(3,14,8,14,8,18,16,18,16,14,21,14,21,22,3,22,3,14); break
        case "drive":
            g.beginPath(); g.arc(10,12,8,0,Math.PI*2); g.stroke()
            dot(12,9); line(14.3,9,22,9,22,15,19,15); break
        case "sheet": g.strokeRect(2,3,20,18); line(2,9,22,9); line(2,15,22,15); line(9,9,9,21); break
        case "cycle": line(1,12,6,12,10,3,14,21,18,12,23,12); break
        case "plots": line(3,3,3,21,22,21); line(6,16,11,9,15,13,21,5); break
        case "summary": g.strokeRect(4,3,16,18); for(let y of [8,12,16]) line(8,y,16,y); break
        case "inputs":
            line(2,5,7,5); dot(9.4,5); line(12,5,22,5)
            line(2,12,13,12); dot(15.4,12); line(18,12,22,12)
            line(2,19,5,19); dot(7.4,19); line(10,19,22,19)
            break
        case "edit": line(4,16,16,4,20,8,8,20,3,21,4,16); line(13,7,17,11); break
        case "open": line(3,18,3,5,9,5,11,8,20,8,20,11); line(3,19,6,11,22,11,19,19,3,19); break
        case "verify": g.beginPath(); g.arc(12,12,9,0,Math.PI*2); g.stroke(); line(8,12,11,15,16,9); break
        case "step": line(18,5,18,19); line(5,5,14,12,5,19,5,5); break
        case "play": g.beginPath(); g.moveTo(6,3); g.lineTo(21,12); g.lineTo(6,21); g.closePath(); g.fill(); break
        case "pause": g.fillRect(6,4,4,16); g.fillRect(14,4,4,16); break
        case "repeat": line(3,11,3,8,6,5,21,5,18,2); line(21,5,18,8)
            line(21,13,21,16,18,19,3,19,6,22); line(3,19,6,16); break
        case "route": line(2,7,21,7,17,3); line(21,7,17,11)
            line(22,17,3,17,7,13); line(3,17,7,21); break
        }
    }
}
