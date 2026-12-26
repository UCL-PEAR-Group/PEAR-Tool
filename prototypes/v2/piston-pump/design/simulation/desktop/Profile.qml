pragma ComponentBehavior: Bound
import QtQuick

// The chart and drive inspector scrub the same verified time grid.
Item {
    id: profile
    required property var dataset
    required property real fraction
    required property real value
    required property color ink
    signal scrub(real fraction)
    Canvas {
        id: curve
        anchors.fill: parent
        property var dataset: profile.dataset
        onDatasetChanged: requestPaint()
        onHeightChanged: requestPaint()
        onWidthChanged: requestPaint()
        onPaint: {
            const g=getContext("2d")
            g.reset()
            const a=dataset.xy
            if (!a || !a.length || width<1 || height<1) return
            const k=height/(dataset.hi-dataset.lo)
            const zero=Math.min(height, Math.max(0,dataset.hi*k))
            g.lineWidth=2.5; g.strokeStyle=profile.ink; g.lineJoin="round"
            g.beginPath()
            for (let i=0;i<a.length;i+=2) {
                const x=a[i]*width, y=(dataset.hi-a[i+1])*k
                if (i===0) g.moveTo(x,y)
                else g.lineTo(x,y)
            }
            g.stroke()
            g.lineTo(width,zero); g.lineTo(0,zero); g.closePath()
            g.fillStyle=profile.ink; g.globalAlpha=0.09; g.fill()
        }
    }
    Rectangle {
        objectName: profile.objectName+"timeCursor"
        x: profile.fraction*profile.width-width/2; height: profile.height; width: 1.5; color: "#173C51"
        Rectangle {
            objectName: profile.objectName+"valueCursor"
            anchors.horizontalCenter: parent.horizontalCenter
            y: profile.dataset.xy ? profile.height*(profile.dataset.hi-profile.value)/(profile.dataset.hi-profile.dataset.lo)-height/2 : 0
            width: 12; height: 12; radius: 6; color: "white"
            border.width: 3; border.color: profile.ink
        }
    }
    MouseArea {
        anchors.fill: parent
        cursorShape: Qt.CrossCursor
        function move(x) {
            profile.scrub(Math.min(1, Math.max(0, x/width)))
        }
        onPressed: mouse => move(mouse.x)
        onPositionChanged: mouse => { if (pressed) move(mouse.x) }
    }
}
