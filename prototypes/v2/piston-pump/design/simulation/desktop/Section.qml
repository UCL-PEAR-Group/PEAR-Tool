import QtQuick

// Axial projection. The wall, end plates and external rod length are schematic.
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
        if (!available || !hardware || !(hardware.length_mm > 0) || width < 300 || height < 120) return
        const ctx = getContext("2d")
        ctx.reset()
        ctx.font = "12px sans-serif"
        ctx.textBaseline = "middle"

        // The rod-side inner plane is the origin for every axial coordinate.
        const L = hardware.length_mm
        const left = Math.round(width * .16), right = Math.round(width * .90)
        const length = right-left, scale = length/L
        const cy = Math.round(height/2)
        const wall = Math.round(Math.min(15, 6 + height*.03))
        const end = Math.min(46, Math.round(width*.039))
        const y0 = 29+wall, y1 = 2*cy-y0, h = cy-y0
        const rod = Math.max(3, h*hardware.rod_mm/hardware.bore_mm)
        // A centred illustration before the first run carries no result markers.
        const p = left + (fine ? position*scale : length/2)
        const b = hardware.plunger_mm*scale, xa = p-b/2, xb = p+b/2
        const amber = "#FFBC6C", teal = "#71EFDA", pale = "#C3D9E5"

        function line(x1,y1,x2,y2,c,n) {
            ctx.beginPath(); ctx.moveTo(x1,y1); ctx.lineTo(x2,y2)
            ctx.strokeStyle = c; ctx.lineWidth = n || 1; ctx.stroke()
        }
        function box(x,y,w,d,c) {
            ctx.fillStyle = c; ctx.fillRect(x,y,w,d)
        }
        function label(s,x,y,c,align) {
            ctx.textAlign = align || "center"
            ctx.fillStyle = c; ctx.fillText(s,x,y)
        }
        function shade(y,d,stops) {
            const g = ctx.createLinearGradient(0,y,0,y+d)
            for (const stop of stops) g.addColorStop(stop[0],stop[1])
            return g
        }
        function cut(x,y,w,d,paint) {
            box(x,y,w,d,paint)
            ctx.save()
            ctx.beginPath(); ctx.rect(x,y,w,d); ctx.clip()
            ctx.beginPath()
            for (let i=-d; i<w; i+=8) {
                ctx.moveTo(x+i,y+d); ctx.lineTo(x+i+d,y)
            }
            ctx.lineWidth = 1; ctx.strokeStyle = "#38566D"; ctx.stroke()
            ctx.restore()
            line(x,y+.5,x+w,y+.5,"#D0E5EE")
            line(x,y+d-.5,x+w,y+d-.5,"#365169")
        }

        // Fine grid and longitudinal centre line behind the moving assembly.
        for (let x=left%26; x<width; x+=26) line(x+.5,0,x+.5,height,"#17374C")
        for (let y=cy%26; y<height; y+=26) line(0,y+.5,width,y+.5,"#17374C")
        const vented = hardware.mode === "I"
        box(left,y0,xa-left,2*h,shade(y0,2*h,[
            [0,"#102738"],[.5,vented ? "#19364A" : "#23455C"],[1,"#102738"]]))
        box(xb,y0,right-xb,2*h,shade(y0,2*h,[
            [0,"#0F303D"],[.5,"#17505A"],[1,"#0F303D"]]))
        ctx.setLineDash([14,5,3,5])
        line(left,cy+.5,right,cy+.5,"#598193")
        ctx.setLineDash([])

        // The rod translates by the identical amount as the plunger.
        const start = width*.04 + (fine ? p - (left + fine.tdc_mm*scale) : 0)
        box(start,cy-rod,xa-start,2*rod,shade(cy-rod,2*rod,[
            [0,"#53809A"],[.12,"#B3CFDB"],[.34,"#F3FBFF"],
            [.58,"#A6C0D1"],[.85,"#5C8199"],[1,"#A7C2D1"]]))
        line(start,cy-rod,start,cy+rod,"#D5E8EF",1.5)

        // Highlight the plunger faces inside their scaled boundaries.
        const lip = Math.min(6,b*.09)
        box(xa,y0,b,2*h,shade(y0,2*h,[
            [0,"#166C71"],[.08,"#329E9A"],[.26,"#72DFCC"],
            [.46,"#4CC7B6"],[.79,"#24928B"],[.96,"#126A71"],[1,"#259284"]]))
        box(xa,y0,lip,2*h,"rgba(217,255,243,.42)")
        box(xb-lip,y0,lip,2*h,"rgba(3,52,65,.4)")
        if (b>7) {
            line(xa+.5,y0,xa+.5,y1,"#BAFFF1")
            line(xb-.5,y0,xb-.5,y1,"#A4F9E8")
            line(xa+lip,y0,xa+lip,y1,"#23948B")
            line(xb-lip,y0,xb-lip,y1,"#7BD8C4")
        }

        const steel = [[0,"#DAE9F0"],[.2,"#93AFC0"],[.65,"#5C7B92"],[1,"#385B74"]]
        cut(left,y0-wall,length,wall,shade(y0-wall,wall,steel))
        cut(left,y1,length,wall,shade(y1,wall,steel))
        const top = y0-wall-5, bottom = y1+wall+5
        const plate = shade(top,bottom-top,[
            [0,"#89AABD"],[.24,"#A8C1CF"],[.72,"#658CA2"],[1,"#4D718A"]])
        function endPlate(x,y,d,rear) {
            cut(x,y,end,d,plate)
            const outer = rear ? x : x+end-4
            box(outer,y,4,d,shade(y,d,steel))
            line(x+.5,y,x+.5,y+d,"#C5DDE8")
            line(x+end-.5,y,x+end-.5,y+d,"#C5DDE8")
        }
        endPlate(left-end,top,cy-rod-top,true)
        endPlate(left-end,cy+rod,bottom-cy-rod,true)
        endPlate(right,top,bottom-top,false)

        const sideY = cy-(h+rod)/2
        if (xa-left>84 && h-rod>=20)
            label(vented ? "Vented" : "Rod side",(left+xa)/2,sideY,pale)
        if (right-xb>78 && h>22)
            label("Cap side",(xb+right)/2,h-rod>=20 ? sideY : cy-h/2,"#A9ECE1")

        // Reversals are read directly from the verified summary. The marker
        // follows the selected row, including both stationary intervals.
        if (fine) {
            const a = left+fine.bdc_mm*scale, z = left+fine.tdc_mm*scale
            line(a,11.5,z,11.5,pale)
            for (const x of [a,z]) {
                line(x,6,x,21,pale)
                ctx.setLineDash([4,4])
                line(x,22,x,y1+wall,"rgba(232,247,255,.72)")
                ctx.setLineDash([])
            }
            label("BDC",a-7,11,"#D8EAF2","right")
            label("TDC",z+7,11,"#D8EAF2","left")
            line(p,y0-wall,p,y1+wall,amber,2)
            const tip = y1+wall+1
            ctx.beginPath(); ctx.moveTo(p,tip)
            ctx.lineTo(p-5,tip+7); ctx.lineTo(p+5,tip+7)
            ctx.closePath(); ctx.fillStyle = amber; ctx.fill()
        }

        // Fixed end datums and a metric ruler with a readable tick interval.
        const unit = Math.pow(10,Math.floor(Math.log10(70/scale)))
        const step = [1,2,5,10].find(k => k*unit*scale >= 70)*unit
        const base = y1+wall+9
        line(left,base+.5,right,base+.5,"#5F879C")
        for (let i=1; i*step/2<L; ++i) {
            const x = left+i*step/2*scale
            line(x,base,x,base+(i%2 ? 3 : 6),"#89AAB9")
            if (!(i%2) && x<right-58)
                label(String(Number((i*step/2).toPrecision(4))),x,base+12,pale)
        }
        for (const x of [left,right]) line(x,base-3,x,base+5,pale)
        label("0 mm",left,base+11,pale)
        label(L.toFixed(3)+" mm",right,base+11,pale)
        label("+z",left-end-39,11,teal,"right")
        line(left-end-32,11.5,left-end,11.5,teal,1.5)
        line(left-end-6,7.5,left-end,11.5,teal,1.5)
        line(left-end-6,15.5,left-end,11.5,teal,1.5)
    }
}
