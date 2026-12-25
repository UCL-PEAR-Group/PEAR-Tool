import QtQuick

// Axial projection only. No seals, valve states, fluid levels or CAD wall dimensions.
Canvas {
    id: diagram
    required property var hardware
    required property var fine
    required property real position
    onPositionChanged: requestPaint()
    onHardwareChanged: requestPaint()
    onFineChanged: requestPaint()
    onWidthChanged: requestPaint()
    onHeightChanged: requestPaint()
    onPaint: {
        if (!available || width < 100 || height < 60) return
        const ctx = getContext("2d")
        ctx.reset()
        ctx.font = "12px sans-serif"
        const L = hardware.length_mm
        const left = Math.round(width * 0.165), right = Math.round(width * 0.91)
        const length = right-left, scale = length/L
        const cy = Math.round(height/2), h = Math.round((height-86)/2)
        const w = Math.max(17, width*0.037), y0 = cy-h, y1 = cy+h
        const mint = "#51E3C5", pale = "#A5BBCA", ink = "#0D2534"
        function stroke(x1,y1,x2,y2,c,n) {
            ctx.beginPath(); ctx.moveTo(x1,y1); ctx.lineTo(x2,y2)
            ctx.strokeStyle = c; ctx.lineWidth = n || 1; ctx.stroke()
        }
        function block(x,y,b,d,c) {
            ctx.fillStyle = c; ctx.fillRect(x,y,b,d)
        }
        function mark(text,x,y,c,align) {
            ctx.textAlign = align || "center"; ctx.fillStyle = c
            ctx.fillText(text,x,y)
        }
        function metal(x,y,b,d) {
            block(x,y,b,d,"#607E90")
            ctx.save(); ctx.beginPath(); ctx.rect(x,y,b,d); ctx.clip()
            for (let j=-d; j<b; j+=7)
                stroke(x+j,y+d,x+j+d,y,"#39576B",1.5)
            ctx.restore()
            ctx.strokeStyle="#ABC4D2"; ctx.lineWidth=1.1; ctx.strokeRect(x,y,b,d)
        }
        for (let x=left%24;x<width;x+=24) stroke(x,0,x,height,"#1A3748",0.7)
        for (let y=cy%24;y<height;y+=24) stroke(0,y,width,y,"#1A3748",0.7)
        // Every horizontal position inside the barrel uses the same mm-to-pixel map.
        block(left,y0,length,h*2,ink)
        const halfRod = Math.max(3,h*hardware.rod_mm/hardware.bore_mm)
        for (let y of [y0-10,y1]) metal(left,y,length,10)
        metal(left-w,y0-15,w,h+15-halfRod)
        metal(left-w,cy+halfRod,w,h+15-halfRod)
        metal(right,y0-15,w,2*h+30)
        if (fine) {
            const p = left+position*scale, bdc = left+fine.bdc_mm*scale
            const tdc = left+fine.tdc_mm*scale, b = hardware.plunger_mm*scale
            const xa = p-b/2, xb = p+b/2
            block(left,y0,xa-left,2*h,hardware.mode==="I" ? "#152F40" : "#143D49")
            block(xb,y0,right-xb,2*h,"#12464C")
            let rod = ctx.createLinearGradient(0,cy-halfRod,0,cy+halfRod)
            rod.addColorStop(0,"#8DA6BD"); rod.addColorStop(.37,"#F3F9FB")
            rod.addColorStop(1,"#819FB2")
            // Rod length outside the chamber is illustrative. Keep its end outside the rear plate.
            const start = p - (left + length/2 + hardware.design_stroke_mm*scale/2) + width*.03
            block(start,cy-halfRod,xa-start,halfRod*2,rod)
            const piston = ctx.createLinearGradient(0,y0,0,y1)
            piston.addColorStop(0,"#319C99"); piston.addColorStop(.24,"#68D7C0")
            piston.addColorStop(.50,"#46C4B0"); piston.addColorStop(1,"#238D88")
            block(xa,y0,b,2*h,piston)
            ctx.strokeStyle="#95FFDF"; ctx.strokeRect(xa,y0,b,2*h)
            stroke(xa+2,y0,xa+2,y1,"#CDF6E8",2)
            stroke(xb-2,y0,xb-2,y1,"#2B776F",2)
            ctx.setLineDash([6,5])
            for (let x of [bdc,tdc]) stroke(x,y0-24,x,y1+10,"#D8E3EB",1.1)
            ctx.setLineDash([])
            mark("BDC",bdc-5,y0-23,"#E2EFF4","right")
            mark("TDC",tdc+5,y0-23,"#E2EFF4","left")
            stroke(bdc,y0-19,tdc,y0-19,pale)
            stroke(p,y0-11,p,y1+15,"#FFCF7D",2)
            ctx.beginPath(); ctx.moveTo(p,y1+12); ctx.lineTo(p-5,y1+20); ctx.lineTo(p+5,y1+20)
            ctx.closePath(); ctx.fillStyle="#FFCF7D"; ctx.fill()
            mark("z",p,y1+33,"#FFDC9F")
            if (xa-left>83) mark(hardware.mode==="I" ? "Vented" : "Rear",(left+xa)/2,cy-h*.43,pale)
            if (right-xb>74) mark("Cap",(xb+right)/2,cy-h*.43,pale)
        } else {
            mark("Run the case to inspect the recorded stroke",(left+right)/2,cy+4,pale)
        }
        mark("0 mm",left,y1+33,"#C4D8E2","right")
        mark(L.toFixed(3)+" mm",right,y1+33,"#C4D8E2","right")
        stroke(left,y1+11,left,y1+20,pale)
        stroke(right,y1+11,right,y1+20,pale)
        mark("+z  →",right,y0-23,mint)
    }
}
