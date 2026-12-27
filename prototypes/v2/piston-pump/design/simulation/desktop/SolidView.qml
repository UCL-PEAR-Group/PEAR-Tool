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
    property bool imported: false
    property var blank: [0]
    property var marker: [0]
    property var access: [0]
    property int drive: 0
    property real shaftAngle: 0
    readonly property real stroke: drive ? (draft.derived.stroke_mm || 0) : 0
    // Right and up carry the full orientation, including roll, through both poles.
    property vector3d across: Qt.vector3d(0,0,1)
    property vector3d vertical: Qt.vector3d(1,0,0)
    readonly property real yaw: Math.atan2(-across.y,across.z)*180/Math.PI
    // Keep single-precision Qt camera vectors local even for remote STEP datums.
    property var origin: [0,0,0]
    property vector3d centre
    property vector3d modelCentre
    property vector3d pivot
    property bool pinned: false
    property real span: 0
    property real zoom: 1
    property bool moving: false
    readonly property real density: Math.min(
        moving || orbit.pressed ? Math.min(1,790/Math.max(1,width),
            Math.sqrt(345000/Math.max(1,width*height))) : Screen.devicePixelRatio,
        2048/Math.max(1,width), 1500/Math.max(1,height))
    function fit() {
        span=0
        zoom=1
        pinned=false
    }
    function camera(a,b) {
        const az=a*Math.PI/180, el=b*Math.PI/180
        across=Qt.vector3d(0,-Math.sin(az),Math.cos(az))
        vertical=Qt.vector3d(Math.cos(el),-Math.sin(el)*Math.cos(az),-Math.sin(el)*Math.sin(az))
        fit()
    }
    function home() {
        if (imported) camera(40,28)
        else if (drive) camera(-18,14)
        else camera(mode===2 ? -19 : -30,mode===2 ? 15 : 18)
    }
    function vector(point) {
        return Qt.vector3d(point[0]-origin[0],point[1]-origin[1],point[2]-origin[2])
    }
    function freeze(hit) {
        if (!span && hit.span) {
            if (imported) origin=hit.target
            centre=vector(hit.target)
            modelCentre=centre
            span=hit.span
        }
    }
    function scaleBy(factor,x=width/2,y=height/2) {
        if (!span) freeze(design.inspectFrame(model.displayed,.5,.5))
        const next=Math.max(.18,Math.min(24,zoom*factor))
        const offset=across.times(x-width/2).plus(vertical.times(height/2-y))
        centre=centre.plus(offset.times(span/height*(1/zoom-1/next)))
        zoom=next
    }
    function turn(dx,dy) {
        const distance=Math.hypot(dx,dy)
        if (!distance) return
        const axis=vertical.times(-dx).plus(across.times(-dy)).normalized()
        const radians=distance*Math.PI/Math.max(320,Math.min(width,height))
        const c=Math.cos(radians), s=Math.sin(radians)
        // Rotate the camera frame and target together about the picked point.
        function rotate(v) {
            return v.times(c).plus(axis.crossProduct(v).times(s)).plus(axis.times(axis.dotProduct(v)*(1-c)))
        }
        const anchor=pinned ? pivot : modelCentre
        centre=anchor.plus(rotate(centre.minus(anchor)))
        const r=rotate(across).normalized()
        const normal=r.crossProduct(rotate(vertical)).normalized()
        vertical=normal.crossProduct(r).normalized()
        across=r
    }
    Component.onCompleted: home()
    onModeChanged: home()
    onDriveChanged: home()
    readonly property string geometryKey: draft.key
    onGeometryKeyChanged: if (imported) home(); else fit()
    Keys.onPressed: event => {
        if (event.key===Qt.Key_F && !event.modifiers) { fit(); event.accepted=true }
        if (event.key===Qt.Key_Escape) { pinned=false; event.accepted=true }
    }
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
        readonly property string axes: [scene.across.x,scene.across.y,scene.across.z,
            scene.vertical.x,scene.vertical.y,scene.vertical.z,scene.centre.x+scene.origin[0],
            scene.centre.y+scene.origin[1],scene.centre.z+scene.origin[2],scene.span].join(",")
        readonly property string pixels: Math.round(width*scene.density)+"/"+Math.round(height*scene.density)
        readonly property string target: scene.visible && width>1 && height>1 && scene.draft.key && scene.mode>=0 && scene.mode<4
            ? (scene.imported ? "image://mesh/"+scene.draft.key+"/"+pixels+"/"+scene.zoom+"/"+axes+"/"+scene.blank.join(",")+"/"+scene.marker.join(",")
                  +(scene.access[0] ? "/"+scene.access.join(",") : "")
              : "image://assembly/"+scene.draft.key+"/"+pixels+"/"+scene.position+"/"+scene.zoom+"/"+scene.mode+"/"+scene.highlighted+
                "/"+[scene.drive,scene.stroke,scene.shaftAngle].join(",")+","+axes) : ""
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
        acceptedButtons: Qt.LeftButton | Qt.MiddleButton
        property real px
        property real py
        property real anchorX
        property real anchorY
        property bool dragging: false
        property int gesture
        property var hit
        cursorShape: !dragging ? Qt.OpenHandCursor : gesture===1 ? Qt.SizeAllCursor
                       : gesture===2 ? Qt.SizeVerCursor : Qt.ClosedHandCursor
        onPressed: event => {
            scene.forceActiveFocus()
            px=anchorX=event.x
            py=anchorY=event.y
            dragging=false
            gesture=event.button!==Qt.MiddleButton ? 0 : (event.modifiers & Qt.ControlModifier) ? 1
                      : (event.modifiers & Qt.ShiftModifier) ? 2 : 0
            hit=scene.design.inspectFrame(model.displayed,px/width,py/height)
        }
        onReleased: event => {
            if (!dragging && hit.span && !gesture) {
                if (event.button===Qt.MiddleButton) {
                    scene.freeze(hit)
                    scene.pinned=!!hit.part
                    if (scene.pinned) scene.pivot=scene.vector(hit.point)
                } else scene.picked(hit.part)
            }
            dragging=false
        }
        onCanceled: dragging=false
        onPositionChanged: event => {
            if (!pressed) return
            const dx=event.x-px, dy=event.y-py
            if (!dragging && Math.hypot(dx,dy)<4) return
            dragging=true
            scene.freeze(hit)
            if (gesture===1) {
                const delta=scene.vertical.times(dy).minus(scene.across.times(dx))
                scene.centre=scene.centre.plus(delta.times(scene.span/(height*scene.zoom)))
            } else if (gesture===2) scene.scaleBy(Math.exp(-dy*.009),anchorX,anchorY)
            else scene.turn(dx,dy)
            px=event.x; py=event.y
        }
        onWheel: event => scene.scaleBy(Math.pow(1.15,event.angleDelta.y/120),event.x,event.y)
        onDoubleClicked: event => {
            if (event.button===Qt.MiddleButton) scene.fit()
            else scene.home()
        }
    }
    Rectangle {
        objectName: "pivotMark"
        visible: scene.pinned && scene.span>0
        readonly property vector3d offset: scene.pivot.minus(scene.centre)
        readonly property real scaleFactor: scene.height*scene.zoom/Math.max(scene.span,.001)
        x: scene.width/2+offset.dotProduct(scene.across)*scaleFactor-7
        y: scene.height/2-offset.dotProduct(scene.vertical)*scaleFactor-7
        width: 14; height: 14; radius: 7; color: "#91304650"; border.width: 2; border.color: "#FFF4A7"
        Rectangle { anchors.centerIn: parent; width: 4; height: 4; radius: 2; color: "white" }
    }
    Label {
        anchors.centerIn: parent; width: parent.width-64; horizontalAlignment: Text.AlignHCenter
        color: "#FADAA9"; wrapMode: Text.Wrap; textFormat: Text.PlainText
        visible: !!text
        text: scene.draft.geometryError || (model.status===Image.Error ? "3D view unavailable. Run python3 pear.py setup and reopen the app." : "")
    }
}
