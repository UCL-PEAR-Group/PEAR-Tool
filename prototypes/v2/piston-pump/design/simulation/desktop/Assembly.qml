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
    readonly property real position: verified ? (studio.cursor.z || 0) : (draft.derived.length_mm || 0)/2
    property int mode: 1
    property bool axial: mode===4
    property int selected: [1,0,2,3,4].indexOf(mode)
    radius: 10; color: "#102B40"; clip: true
    readonly property var design: studio.design
    readonly property int partId: design.selection
    function choosePart(number) {
        if ((mode===3 && number>0 && number<4) || (mode===0 && number===4))
            mode=2
        if (axial && number>0) mode=1
        design.selectPart(number)
    }
    ColumnLayout {
        anchors.fill: parent; spacing: 0
        RowLayout {
            Layout.fillWidth: true; Layout.leftMargin: 16; Layout.rightMargin: 15; Layout.preferredHeight: 57
            Label { text: "Assembly"; color: "#F5F9FB"; font.pixelSize: 19; font.weight: Font.DemiBold }
            Item { Layout.fillWidth: true }
            Choices {
                objectName: "cut"
                options: ["Cutaway","Solid","Exploded","Piston","Axial"]
                Layout.preferredWidth: Math.min(510,assembly.width-158)
                current: assembly.selected
                onChosen: index => {
                    assembly.mode=[1,0,2,3,4][index]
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
            Label {
                visible: !assembly.axial && assembly.width>775 && !assembly.draft.geometryError
                anchors.top: parent.top; anchors.right: parent.right; anchors.margins: 17
                text: "Click to select   ·   Drag to orbit   ·   Scroll to zoom"
                color: "#B4CCDB"; font.pixelSize: 12
            }
            Column {
                x: 17; y: 17; spacing: 5; visible: !assembly.axial && !assembly.draft.geometryError
                Label {
                    color: "#E2F2FA"; font.pixelSize: 13; font.weight: Font.DemiBold
                    text: assembly.verified ? assembly.studio.cursor.phase : (assembly.draft.dirty ? "Draft" : "Centred preview")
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
                SmallButton { dark: true; text: "Reset"; objectName: "home3d"; onClicked: solid.home() }
            }
            Row {
                anchors.bottom: parent.bottom; anchors.right: parent.right; anchors.margins: 15; spacing: 6
                visible: !assembly.axial
                SmallButton { dark: true; text: "Side"; objectName: "side"; onClicked: solid.camera(0,0) }
                SmallButton { dark: true; text: "Rod end"; objectName: "rear"; onClicked: solid.camera(-90,0) }
                SmallButton { dark: true; text: "Cap end"; objectName: "cap"; onClicked: solid.camera(90,0) }
            }
        }
        RowLayout {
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
