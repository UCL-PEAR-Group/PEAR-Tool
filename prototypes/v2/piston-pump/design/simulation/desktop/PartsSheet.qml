pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: table
    required property var design
    readonly property var draft: design.state
    readonly property real cellWidth: Math.min(119,Math.floor((width-203)/5))
    spacing: 0
    function sizeText(value) {
        if (value==null) return "—"
        return value!==0 && Math.abs(value)<0.0001 ? value.toExponential(2) : Number(value.toFixed(6)).toString()
    }
    component Cell: Label {
        font.pixelSize: 13
        color: "#1B4055"
        horizontalAlignment: Text.AlignRight
        Layout.preferredWidth: table.cellWidth
        elide: Text.ElideRight
        textFormat: Text.PlainText
    }
    Rectangle {
        Layout.fillWidth: true; implicitHeight: 36; color: "#1B4055"
        RowLayout {
            anchors.fill: parent; anchors.leftMargin: 12; anchors.rightMargin: 15; spacing: 5
            Label { text: "Dimension (mm)"; font.pixelSize: 12; color: "white"; font.bold: true; Layout.fillWidth: true }
            Repeater {
                model: ["Nominal","Lower dev.","Upper dev.","Minimum","Maximum"]
                Cell {
                    required property string modelData
                    text: modelData; color: "white"; font.weight: Font.DemiBold; font.pixelSize: 12
                    rightPadding: 4
                }
            }
        }
    }
    ScrollView {
        id: grid
        Layout.fillHeight: true; Layout.fillWidth: true
        clip: true; contentWidth: availableWidth; ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
        Column {
            width: grid.availableWidth
            Repeater {
                model: table.design.components
                Column {
                    id: part
                    required property var modelData
                    readonly property bool chosen: table.design.selection===modelData.id
                    readonly property var sizes: table.draft.dimensions[modelData.key] || []
                    width: grid.availableWidth
                    Rectangle {
                        width: parent.width; height: 43
                        color: part.chosen ? "#D8EFEA" : "#E8F0F6"
                        RowLayout {
                            anchors.fill: parent; anchors.leftMargin: 11; anchors.rightMargin: 16; spacing: 10
                            Label { text: part.modelData.label; font.pixelSize: 14; font.bold: true; color: "#14384C"; Layout.preferredWidth: 119 }
                            Label { text: "Material"; font.pixelSize: 12; color: "#416176" }
                            SpecInput {
                                design: table.design; material: true
                                fieldKey: part.modelData.key+"_material"
                                objectName: "sheetSpec-"+fieldKey
                                description: part.modelData.label+" material"
                                Layout.fillWidth: true
                                onActiveFocusChanged: if (activeFocus) table.design.selectPart(part.modelData.id)
                            }
                            SmallButton {
                                text: part.chosen ? "Selected" : "Inspect"
                                objectName: "inspect-"+part.modelData.key
                                primary: part.chosen; Layout.preferredWidth: 89
                                onClicked: table.design.selectPart(part.modelData.id)
                            }
                        }
                    }
                    Repeater {
                        model: part.modelData.dimensions
                        Rectangle {
                            id: line
                            required property int index
                            required property var modelData
                            readonly property var size: part.sizes[index]
                            readonly property string prefix: part.modelData.key+"_"+modelData.key
                            width: parent.width; height: 40
                            color: index%2 ? "#F3F7FA" : "white"
                            RowLayout {
                                anchors.fill: parent; anchors.leftMargin: 12; anchors.rightMargin: 15; spacing: 5
                                Label {
                                    text: line.modelData.label; font.pixelSize: 13; color: "#183A50"
                                    Layout.fillWidth: true; wrapMode: Text.Wrap
                                }
                                Cell { text: table.sizeText(line.size?.nominal); rightPadding: 5 }
                                Repeater {
                                    model: ["lo","hi"]
                                    SpecInput {
                                        required property string modelData
                                        design: table.design; fieldKey: line.prefix+"_"+modelData
                                        objectName: "sheetSpec-"+fieldKey
                                        description: part.modelData.label+" "+line.modelData.label+
                                                     (modelData==="lo" ? " lower" : " upper")+" deviation in mm"
                                        Layout.preferredWidth: table.cellWidth
                                        onActiveFocusChanged: if (activeFocus) {
                                            table.design.selectPart(part.modelData.id)
                                            const area=grid.contentItem
                                            const y=part.y+line.y
                                            if(y<area.contentY) area.contentY=y
                                            if(y+line.height>area.contentY+area.height) area.contentY=y+line.height-area.height
                                        }
                                    }
                                }
                                Cell { text: table.sizeText(line.size?.low); color: "#006D64"; rightPadding: 5 }
                                Cell { text: table.sizeText(line.size?.high); color: "#006D64"; rightPadding: 5 }
                            }
                        }
                    }
                }
            }
        }
    }
}
