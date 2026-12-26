pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls

Item {
    id: scene
    required property var draft
    required property var design
    property int highlighted: 0
    signal picked(int partId)
    required property real position
    required property int mode
    property real yaw: -30
    property real pitch: 18
    property real zoom: 1
    property bool moving: false
    readonly property real density: Math.min(
        moving || orbit.pressed ? Math.min(1,790/Math.max(1,width)) : Screen.devicePixelRatio,
        2048/Math.max(1,width), 1500/Math.max(1,height))
    function camera(a,b) { yaw=a; pitch=b; zoom=1 }
    function home() { camera(mode===2 ? -19 : -30,mode===2 ? 15 : 18) }
    function scaleBy(k) { zoom=Math.max(.42,Math.min(4.5,zoom*k)) }
    onModeChanged: home()
    clip: true
    Canvas {
        anchors.fill: parent
        onWidthChanged: requestPaint()
        onHeightChanged: requestPaint()
        onPaint: {
            const g=getContext("2d")
            g.reset()
            const bg=g.createRadialGradient(width*.5,height*.45,0,width*.5,height*.45,width*.64)
            bg.addColorStop(0,"#204A60"); bg.addColorStop(1,"#0D2639")
            g.fillStyle=bg; g.fillRect(0,0,width,height)
            g.fillStyle="#325366"
            for(let x=10; x<width; x+=23)
                for(let y=10; y<height; y+=23) g.fillRect(x,y,1.35,1.35)
        }
    }
    Image {
        id: model
        objectName: "solidImage"
        anchors.fill: parent
        cache: false
        asynchronous: true
        retainWhileLoading: true
        smooth: true
        visible: source.toString().length>0
        readonly property string target: scene.visible && width>1 && height>1 && scene.draft.key && scene.mode>=0 && scene.mode<4
            ? "image://assembly/"+scene.draft.key+"/"+Math.round(width*scene.density)+"/"+
              Math.round(height*scene.density)+"/"+scene.position+"/"+scene.yaw+"/"+scene.pitch+"/"+scene.zoom+"/"+scene.mode+"/"+scene.highlighted : ""
        // At most one asynchronous frame in flight. Always pick up the latest pose.
        function updateFrame() {
            if (!target || status!==Image.Loading)
                source=target
        }
        onTargetChanged: Qt.callLater(updateFrame)
        property url displayed
        onStatusChanged: {
            if (status===Image.Ready) displayed=source
            if (status===Image.Null || status===Image.Error) displayed=""
            if ((status===Image.Ready || status===Image.Error) && source.toString()!==target)
                Qt.callLater(updateFrame)
        }
    }
    MouseArea {
        id: orbit
        anchors.fill: parent
        property real px
        property real py
        property bool dragging: false
        property url frame
        cursorShape: dragging ? Qt.ClosedHandCursor : Qt.OpenHandCursor
        onPressed: event => {
            px=event.x; py=event.y; dragging=false
            frame=model.displayed
        }
        onReleased: event => {
            if (!dragging && frame.toString())
                scene.picked(scene.design.pickPart(frame,px/width,py/height))
            dragging=false
        }
        onCanceled: dragging=false
        onPositionChanged: event => {
            if (!pressed) return
            if (!dragging && Math.hypot(event.x-px,event.y-py)<4) return
            dragging=true
            scene.yaw=(scene.yaw+(event.x-px)*0.48+540)%360-180
            scene.pitch=Math.max(-85,Math.min(85,scene.pitch-(event.y-py)*.48))
            px=event.x; py=event.y
        }
        onWheel: event => scene.scaleBy(Math.pow(1.12,event.angleDelta.y/120))
        onDoubleClicked: scene.home()
    }
    Label {
        anchors.centerIn: parent; width: parent.width-64; horizontalAlignment: Text.AlignHCenter
        color: "#FADAA9"; wrapMode: Text.Wrap; textFormat: Text.PlainText
        visible: !!text
        text: scene.draft.geometryError || (model.status===Image.Error ? "3D view unavailable. Run python3 pear.py setup and reopen the app." : "")
    }
}
