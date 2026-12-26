pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: assembly
    required property var studio
    required property var record
    required property bool moving
    readonly property var draft: studio.design.state
    readonly property bool verified: !!record.fine && !draft.dirty
    readonly property real position: verified ? (studio.cursor.z || 0) : (draft.derived.length_mm || 0)/2 + (driveView ? [-.5,0,.5,0][pose]*stroke : 0)
    required property bool driveView
    readonly property int drive: !driveView ? 0 : draft.raw.drive==="disc" ? 2 : 1
    readonly property real stroke: draft.derived.stroke_mm || 0
    // Only verified runs provide a time, velocity or acceleration. The static
    // preview poses correspond to quarter turns or fractions of the screw lead.
    property int pose: 1
    readonly property real angle: verified ? (studio.cursor.angleRad || 0)
        : drive===2 ? pose*Math.PI/2 : [0,.5,1,.5][pose]*stroke*2*Math.PI/12
    signal inspecting()
    function jump(index) {
        if (!verified) { pose=index; return }
        inspecting()
        const moves=record.chart.phases.filter(p=>!p.hold)
        const move=moves[index<2 ? 0 : 1]
        studio.select(index%2 ? Math.round((move.start+move.end)/2) : (index ? moves[0].end : moves[0].start))
    }
    onDriveViewChanged: if (driveView && design) design.selectPart(0)
    property int pumpMode: 1
    property int driveMode: 1
    readonly property int mode: driveView ? driveMode : pumpMode
    property bool axial: mode===4
    property int selected: [1,0,2,3,4].indexOf(mode)
    radius: 10; color: "#102B40"; clip: true
    readonly property var design: studio.design
    readonly property int partId: design.selection
    function choosePart(number) {
        if (driveView) {
            design.selectPart(number===6 ? 0 : number)
            return
        }
        if ((mode===3 && number>0 && number<4) || (mode===0 && number===4))
            pumpMode=2
        if (axial && number>0) pumpMode=1
        design.selectPart(number)
    }
    ColumnLayout {
        anchors.fill: parent; spacing: 0
        RowLayout {
            Layout.fillWidth: true; Layout.leftMargin: 16; Layout.rightMargin: 15; Layout.preferredHeight: 57
            Label { text: assembly.driveView ? (assembly.drive===1 ? "Leadscrew" : "Eccentric disc") : "Assembly"; color: "#F5F9FB"; font.pixelSize: 19; font.weight: Font.DemiBold }
            Item { Layout.fillWidth: true }
            Choices {
                visible: assembly.driveView
                objectName: "housing"
                options: ["Cutaway","Solid"]
                Layout.preferredWidth: 195
                current: assembly.driveMode===1 ? 0 : 1
                onChosen: index => assembly.driveMode=1-index
            }
            Choices {
                visible: !assembly.driveView
                objectName: "cut"
                options: ["Cutaway","Solid","Exploded","Piston","Axial"]
                Layout.preferredWidth: Math.min(510,assembly.width-158)
                current: assembly.selected
                onChosen: index => {
                    assembly.pumpMode=[1,0,2,3,4][index]
                    if (assembly.mode===3 && assembly.partId<4) assembly.design.selectPart(4)
                    solid.home()
                }
            }
        }
        Item {
            Layout.fillHeight: true; Layout.fillWidth: true
            SolidView {
                id: solid
                objectName: "orbit"
                anchors.fill: parent
                visible: !assembly.axial
                drive: assembly.drive
                shaftAngle: assembly.driveView ? assembly.angle : 0
                draft: assembly.draft; position: assembly.position
                design: assembly.design; highlighted: assembly.partId
                onPicked: number => assembly.choosePart(number)
                mode: assembly.mode; moving: assembly.moving
            }
            Section {
                anchors.fill: parent; anchors.margins: 15
                visible: assembly.axial && !assembly.draft.geometryError
                hardware: assembly.draft.geometryError ? null : assembly.draft.case
                fine: assembly.verified ? assembly.record.fine : null
                position: assembly.position
            }
            Label {
                visible: assembly.axial && !!assembly.draft.geometryError
                text: assembly.draft.geometryError || ""; color: "#FDD7A9"; anchors.centerIn: parent
            }
            Orientation {
                viewport: solid
                anchors.top: parent.top; anchors.right: parent.right; anchors.margins: 6
                visible: !assembly.axial && !assembly.draft.geometryError
            }
            Label {
                visible: !assembly.axial && assembly.width>775 && !assembly.draft.geometryError
                anchors.top: parent.top; anchors.right: parent.right; anchors.topMargin: 17; anchors.rightMargin: 105
                text: solid.pinned ? "Pivot locked   ·   Esc to release" : "Middle drag to orbit   ·   Middle click to set pivot"
                color: "#B4CCDB"; font.pixelSize: 12
            }
            Column {
                x: 17; y: 17; spacing: 5; visible: !assembly.axial && !assembly.draft.geometryError
                Label {
                    color: "#E2F2FA"; font.pixelSize: 13; font.weight: Font.DemiBold
                    text: assembly.verified ? assembly.studio.cursor.phase : (assembly.driveView ? "Static preview" : assembly.draft.dirty ? "Draft" : "Centred preview")
                }
                Label {
                    text: "z   "+assembly.position.toFixed(3)+" mm"
                    color: "#FFCE85"; font.pixelSize: 14; font.weight: Font.DemiBold
                }
            }
            Row {
                anchors.bottom: parent.bottom; anchors.left: parent.left; anchors.margins: 15; spacing: 6
                visible: !assembly.axial
                SmallButton { dark: true; text: "−"; objectName: "zoomOut"; onClicked: solid.scaleBy(0.8); hint: "Zoom out" }
                SmallButton { dark: true; text: "+"; objectName: "zoomIn"; onClicked: solid.scaleBy(1.25); hint: "Zoom in" }
                SmallButton { dark: true; text: "Fit"; objectName: "fit3d"; onClicked: solid.fit(); hint: "Fit to window (F)" }
                SmallButton { dark: true; text: "Reset"; objectName: "home3d"; onClicked: solid.home() }
            }
            Row {
                anchors.bottom: parent.bottom; anchors.right: parent.right; anchors.margins: 15; spacing: 6
                visible: !assembly.axial
                SmallButton {
                    dark: true; text: "Controls"
                    onClicked: help.open()
                    Popup {
                        id: help
                        y: -implicitHeight-8; x: parent.width-width; padding: 14
                        contentItem: Label {
                            color: "#183C50"; lineHeight: 1.45; font.pixelSize: 13
                            text: "Orbit     Middle or left drag\nPivot     Middle click a surface · Esc clears\nPan       Ctrl + middle drag\nZoom    Wheel or Shift + middle drag\nFit         Double middle click or F\nSelect   Left click a pump part"
                        }
                    }
                }
                SmallButton { dark: true; text: "Side"; objectName: "side"; onClicked: solid.camera(0,0) }
                SmallButton { dark: true; text: "Rod end"; objectName: "rear"; onClicked: solid.camera(-90,0) }
                SmallButton { dark: true; text: "Cap end"; objectName: "cap"; onClicked: solid.camera(90,0) }
            }
        }
        RowLayout {
            visible: assembly.driveView
            Layout.preferredHeight: 54; Layout.leftMargin: 14; Layout.rightMargin: 14; spacing: 7
            SmallButton {
                text: "Drive"; dark: true; visible: !!assembly.partId
                onClicked: assembly.design.selectPart(0)
            }
            Label {
                text: assembly.verified ? "Jump to" : "Preview"
                color: "#BBD1DC"; Layout.rightMargin: 4; font.pixelSize: 13
            }
            Repeater {
                model: ["BDC","Mid advance","TDC","Mid return"]
                SmallButton {
                    required property int index
                    required property string modelData
                    objectName: "pose"+index
                    text: modelData
                    dark: true
                    primary: !assembly.verified && assembly.pose===index
                    onClicked: assembly.jump(index)
                }
            }
            Item { Layout.fillWidth: true }
            Label {
                visible: assembly.width>815
                color: "#BBD1DC"; font.pixelSize: 12
                text: assembly.drive===2 ? "Scotch yoke   ·   Pin in slot" : "Direct drive   ·   TR12×12"
            }
        }
        RowLayout {
            visible: !assembly.driveView
            Layout.preferredHeight: 54; Layout.leftMargin: 14; Layout.rightMargin: 14; spacing: 6
            Label {
                text: "PARTS"; font.letterSpacing: 1; font.pixelSize: 11; font.bold: true
                color: "#AAC6D8"; Layout.rightMargin: 6
            }
            Repeater {
                model: assembly.design.components
                Button {
                    id: chip
                    required property var modelData
                    readonly property int number: modelData.id
                    readonly property bool current: assembly.partId===number
                    objectName: "part"+number
                    Layout.fillWidth: true; Layout.preferredWidth: 110
                    implicitHeight: 33
                    Accessible.checkable: true; Accessible.checked: current
                    text: modelData.label
                    onClicked: assembly.choosePart(number)
                    contentItem: Row {
                        spacing: 6
                        Rectangle {
                            width: 8; height: 8; radius: 2; anchors.verticalCenter: parent.verticalCenter
                            color: chip.current ? "#9A5B0A" : ["","#B8CFDF","#40B9BC","#40B9BC","#FFAC4D","#E7F1F5"][chip.number]
                        }
                        Label {
                            id: title
                            anchors.verticalCenter: parent.verticalCenter
                            color: chip.current ? "#5A3709" : "#E3EEF5"; text: chip.text
                            font.pixelSize: 13; font.weight: Font.DemiBold
                        }
                        leftPadding: Math.max(0,(chip.width-title.implicitWidth-14)/2-chip.leftPadding)
                    }
                    background: Rectangle {
                        radius: 5
                        color: chip.current ? "#FFD478" : chip.hovered ? "#30536A" : "#1C4056"
                        border.color: chip.visualFocus ? "white" : chip.current ? "#FFC652" : "#34586B"
                    }
                }
            }
            Label {
                visible: assembly.width>870
                color: "#BBD1DC"; font.pixelSize: 12; Layout.leftMargin: 8
                text: assembly.axial ? "Axial scale only" : (assembly.mode===2 ? "Illustrative spacing" : (assembly.partId ? "Selected in gold" : "Select a component"))
            }
        }
    }
}
