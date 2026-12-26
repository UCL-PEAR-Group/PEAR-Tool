pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: panel
    required property var design
    signal dismissed()
    readonly property var draft: design.state
    readonly property var part: design.components[Math.max(0,design.selection-1)]
    readonly property var sizes: draft.dimensions[part.key] || []
    readonly property var fit: draft.fits.find(item=>item.outer===part.key || item.inner===part.key)
    readonly property bool measured: !!fit && fit.low!=null
    readonly property bool warning: measured && fit.low<=0
    readonly property bool small: height<710
    property bool tolerances: false
    onPartChanged: scroll.contentItem.contentY=0
    onTolerancesChanged: scroll.contentItem.contentY=0
    color: "#FFFFFF"; border.color: "#D3E0E7"; radius: 10
    function mm(value) {
        if(value==null) return "—"
        return value!==0 && Math.abs(value)<0.0001 ? value.toExponential(2) : Number(value.toFixed(6)).toString()
    }
    component Caption: Label {
        font.pixelSize: 12
        color: "#4C687C"
        wrapMode: Text.Wrap
        textFormat: Text.PlainText
    }
    ColumnLayout {
        anchors.fill: parent; anchors.margins: 15; spacing: panel.small ? 8 : 12
        RowLayout {
            spacing: 8
            Glyph { name: "assembly"; ink: "#00746C" }
            Label {
                text: panel.part.label; color: "#103349"
                Layout.fillWidth: true; font.pixelSize: 19; font.weight: Font.DemiBold
            }
            SmallButton { text: "All inputs"; objectName: "allParameters"; onClicked: panel.dismissed() }
        }
        ColumnLayout {
            spacing: 6
            Caption { text: "MATERIAL OR GRADE"; font.pixelSize: 11; font.bold: true; font.letterSpacing: 1.1 }
            RowLayout {
                spacing: 5
                SpecInput {
                    id: material
                    Layout.fillWidth: true; design: panel.design; material: true
                    description: panel.part.label+" material or grade"
                    fieldKey: panel.part.key+"_material"
                }
                SmallButton {
                    id: openList
                    objectName: "chooseMaterial"
                    text: "Choose"; hint: "Select a material or type your own grade"
                    onClicked: materials.open()
                    Menu {
                        id: materials
                        padding: 5
                        background: Rectangle { color: "white"; border.color: "#BFCFDB"; radius: 7 }
                        width: Math.max(220,material.width)
                        x: openList.width-width; y: openList.height+2
                        component Option: MenuItem {
                            id: option
                            implicitHeight: 34
                            contentItem: Label {
                                text: option.text; font.pixelSize: 13; color: option.highlighted ? "#00675D" : "#15384E"
                                leftPadding: 6; verticalAlignment: Text.AlignVCenter
                            }
                            background: Rectangle { radius: 4; color: option.highlighted ? "#DDF4EE" : "white" }
                        }
                        Option {
                            text: "Unassigned"
                            onTriggered: panel.design.edit(material.fieldKey,"")
                        }
                        Repeater {
                            model: panel.design.materials
                            Option {
                                required property string modelData
                                required property int index
                                objectName: "materialOption"+index
                                text: modelData
                                onTriggered: panel.design.edit(material.fieldKey,modelData)
                            }
                        }
                    }
                }
            }
            Caption { text: "Material is recorded only. Motion uses nominal sizes."; Layout.fillWidth: true }
        }
        Choices {
            objectName: "partTab"; Layout.fillWidth: true
            options: ["Dimensions","Tolerances"]; current: panel.tolerances ? 1 : 0
            onChosen: index => panel.tolerances=index===1
        }
        ScrollView {
            id: scroll
            contentHeight: panel.tolerances ? limits.implicitHeight : nominal.implicitHeight
            Layout.fillWidth: true; Layout.fillHeight: true
            clip: true; contentWidth: availableWidth; ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
            Column {
                id: nominal
                width: scroll.availableWidth-9
                spacing: panel.small ? 7 : 10
                visible: !panel.tolerances
                Repeater {
                    model: panel.part.inputs
                    RowLayout {
                        id: dimension
                        required property string modelData
                        readonly property var field: panel.design.fields.find(f=>f.key===modelData)
                        width: parent.width; height: panel.small ? 34 : 38; spacing: 6
                        Label {
                            text: dimension.field.label; font.pixelSize: 13; color: "#2A495F"
                            Layout.fillWidth: true; wrapMode: Text.Wrap
                        }
                        InputCell {
                            Layout.preferredWidth: 147
                            prefix: "component-"; design: panel.design; field: dimension.field
                        }
                        Caption {
                            text: dimension.field.unit==="fraction" ? "ratio" : dimension.field.unit
                            Layout.preferredWidth: 29
                        }
                    }
                }
                Caption {
                    width: parent.width; topPadding: 3; lineHeight: 1.15
                    text: [
                        "The bore and wall set the outside diameter of the barrel and both plates.",
                        "Both plates share thickness, port diameter and offset. Shaft clearance is radial.",
                        "Both plates share thickness, port diameter and offset. Their tolerances are independent.",
                        "Plunger clearance is radial. Groove pitch is measured between centres.",
                        "Overhang is measured beyond the rear plate at the design stroke limit."
                    ][panel.part.id-1]
                }
                Rectangle { width: parent.width; height: 1; color: "#DFE9EF" }
                Caption { text: "NOMINAL SIZES"; font.bold: true; font.pixelSize: 11; font.letterSpacing: 1.1 }
                Repeater {
                    model: panel.part.dimensions
                    RowLayout {
                        id: sizeRow
                        required property int index
                        required property var modelData
                        width: parent.width
                        Caption { text: sizeRow.modelData.label; Layout.fillWidth: true }
                        Label {
                            text: panel.mm(panel.sizes[sizeRow.index]?.nominal)+" mm"
                            color: "#006E63"; font.pixelSize: 13; font.weight: Font.DemiBold
                        }
                    }
                }
            }
            Column {
                id: limits
                width: scroll.availableWidth-9
                visible: panel.tolerances
                spacing: panel.small ? 5 : 9
                Caption {
                    width: parent.width
                    text: "Enter signed deviations in mm. Leave both blank for an unspecified tolerance."
                }
                RowLayout {
                    width: parent.width; spacing: 6
                    Caption { text: "Nominal (mm)"; Layout.fillWidth: true; font.bold: true }
                    Caption { text: "Lower"; Layout.preferredWidth: 76; horizontalAlignment: Text.AlignHCenter; font.bold: true }
                    Caption { text: "Upper"; Layout.preferredWidth: 76; horizontalAlignment: Text.AlignHCenter; font.bold: true }
                }
                Repeater {
                    model: panel.part.dimensions
                    Column {
                        id: band
                        required property var modelData
                        required property int index
                        readonly property string prefix: panel.part.key+"_"+modelData.key
                        readonly property var size: panel.sizes[index]
                        width: parent.width; spacing: 4
                        Rectangle { width: parent.width; height: 1; color: "#E3EDF2" }
                        RowLayout {
                            width: parent.width; spacing: 6
                            Column {
                                Layout.fillWidth: true; spacing: 2
                                Label { text: band.modelData.label; font.pixelSize: 13; color: "#193F58"; wrapMode: Text.Wrap; width: parent.width }
                                Caption { text: panel.mm(band.size?.nominal) }
                            }
                            SpecInput {
                                design: panel.design; fieldKey: band.prefix+"_lo"
                                description: band.modelData.label+" lower deviation, mm"
                            }
                            SpecInput {
                                design: panel.design; fieldKey: band.prefix+"_hi"
                                description: band.modelData.label+" upper deviation, mm"
                            }
                        }
                        Caption {
                            width: parent.width; visible: band.size?.low!=null; color: "#006F65"
                            text: "Limits   "+panel.mm(band.size?.low)+" to "+panel.mm(band.size?.high)+" mm"
                        }
                    }
                }
            }
        }
        Rectangle {
            Layout.fillWidth: true; implicitHeight: result.implicitHeight+20; radius: 7
            color: panel.warning ? "#FFF0D9" : panel.measured ? "#E0F5F1" : "#EDF4F8"
            Column {
                id: result
                x: 11; width: parent.width-22; anchors.verticalCenter: parent.verticalCenter; spacing: 5
                Caption {
                    width: parent.width; font.bold: true
                    color: panel.warning ? "#913D11" : "#173F55"
                    text: panel.fit ? panel.fit.label+"   ·   Diametral clearance" : "Drawing specifications"
                }
                Column {
                    id: comparison
                    width: parent.width; spacing: 4
                    visible: panel.measured && panel.tolerances && !panel.small
                    readonly property bool bore: panel.fit?.outer==="barrel"
                    readonly property var hole: panel.draft.dimensions[panel.fit?.outer]?.find(
                        d=>d.key===(bore ? "bore_mm" : "gland_mm"))
                    readonly property var shaft: panel.draft.dimensions[panel.fit?.inner]?.find(
                        d=>d.key===(bore ? "plunger_od_mm" : "rod_mm"))
                    readonly property real start: Math.min(hole?.low ?? 0,shaft?.low ?? 0)
                    readonly property real end: Math.max(hole?.high ?? 0,shaft?.high ?? 0)
                    function at(x) { return end>start ? (x-start)/(end-start) : 0.5 }
                    Repeater {
                        model: comparison.visible ? 2 : 0
                        Column {
                            id: gauge
                            required property int index
                            readonly property var size: index===0 ? comparison.hole : comparison.shaft
                            width: comparison.width; spacing: 4
                            RowLayout {
                                width: parent.width
                                Caption {
                                    text: gauge.index===0 ? (comparison.bore ? "Bore" : "Opening") :
                                                          (comparison.bore ? "Plunger" : "Rod")
                                    Layout.fillWidth: true
                                }
                                Caption { text: panel.mm(gauge.size?.low)+" – "+panel.mm(gauge.size?.high)+" mm" }
                            }
                            Rectangle {
                                width: parent.width; height: 6; radius: 3; color: "#C8DDE1"
                                Rectangle {
                                    height: parent.height; radius: 3
                                    x: (parent.width-2)*comparison.at(gauge.size?.low ?? 0)
                                    width: 2+(parent.width-2)*(comparison.at(gauge.size?.high ?? 0)-comparison.at(gauge.size?.low ?? 0))
                                    color: gauge.index===0 ? "#087D7A" : "#CE761F"
                                }
                            }
                        }
                    }
                    Item { width: 1; height: 2 }
                }
                Caption {
                    width: parent.width
                    objectName: "fitRange"
                    font.pixelSize: panel.measured ? 14 : 12
                    color: panel.warning ? "#943A0D" : panel.measured ? "#00665E" : "#4B697E"
                    font.weight: panel.measured ? Font.DemiBold : Font.Normal
                    text: panel.measured ? "Gap   "+panel.mm(panel.fit.low)+" to "+panel.mm(panel.fit.high)+" mm" :
                          panel.draft.error ? "Resolve the input warning to see limits." :
                          panel.fit ? "Set deviations on both mating diameters to see the clearance range." :
                          "Review assigned materials and limits in Sheet → Components."
                }
                Caption {
                    width: parent.width; visible: panel.measured
                    color: panel.warning ? "#943A0D" : "#00665E"
                    text: panel.warning ? (panel.fit.high<0 ? "Interference throughout the range" :
                          panel.fit.low<0 ? "Possible interference" : "Possible contact") : "Positive throughout the size range"
                }
            }
        }
    }
}
