pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: pane
    required property var shop
    readonly property var work: shop.state
    readonly property var features: work.result.features || []
    readonly property var feature: features[index] || ({})
    readonly property int bore: feature.kind==="bore" ? feature.bore : 0
    readonly property var call: work.featureInputs.bores[String(bore)] || ({})
    readonly property string role: call.role || "plain"
    readonly property bool blind: bore>0 && (work.part.bores[bore-1] || {}).kind==="blind"
    readonly property string token: work.token
    readonly property string highlight: feature.status==="blocked" ? "#A23220" : "#00695F"
    property int index: 0
    onTokenChanged: index=0
    onFeaturesChanged: if (index>=features.length) index=0
    onIndexChanged: editor.contentItem.contentY=0
    spacing: 10
    component Note: Label {
        Layout.fillWidth: true; textFormat: Text.PlainText; font.pixelSize: 13
        color: "#385A71"; wrapMode: Text.Wrap; lineHeight: 1.13
    }
    component Heading: Note { font.weight: Font.DemiBold; color: "#183A50" }
    component Field: FeatureField { shop: pane.shop; bore: pane.bore }
    component ToolValue: FeatureField { shop: pane.shop; tool: true; hint: "Unset" }
    component Pick: ComboBox {
        Layout.fillWidth: true; Layout.minimumWidth: 70; Layout.preferredWidth: 1
        implicitHeight: 34; font.pixelSize: 13; font.weight: Font.Medium
        background: Rectangle { radius: 5; color: "#EEF5FA"; border.color: "#CADDE8" }
    }
    Note {
        visible: !pane.features.length
        text: "No complete bore, annular groove, stepped recess or tangent internal radius was recognised. Check the drawing and model."
    }
    RowLayout {
        visible: pane.features.length>0
        Layout.fillWidth: true; spacing: 5
        Pick {
            objectName: "featurePicker"; Accessible.name: "Select measured feature"
            model: pane.features.map(f=>f.id+"   "+f.name)
            currentIndex: pane.index
            onActivated: i => pane.index=i
        }
        SmallButton {
            text: "‹"; implicitWidth: 30; objectName: "previousFeature"; enabled: pane.index>0
            Accessible.name: "Previous feature"; onClicked: pane.index--
        }
        SmallButton {
            text: "›"; implicitWidth: 30; objectName: "nextFeature"; enabled: pane.index+1<pane.features.length
            Accessible.name: "Next feature"; onClicked: pane.index++
        }
    }
    ScrollView {
        id: editor
        clip: true; Layout.fillWidth: true; Layout.fillHeight: true
        contentWidth: availableWidth; ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
        ScrollBar.vertical: ScrollBar { active: true }
        ColumnLayout {
            width: editor.availableWidth-8; spacing: 10
            visible: pane.features.length>0
            Rectangle {
                Layout.fillWidth: true; radius: 6; color: Qt.alpha(pane.highlight,.07)
                implicitHeight: evidence.implicitHeight+20
                ColumnLayout {
                    id: evidence; x: 10; y: 10; width: parent.width-20; spacing: 5
                    Heading { text: pane.feature.summary || ""; color: pane.highlight; font.pixelSize: 14 }
                    Note {
                        text: (["step","counterbore","countersink"].includes(pane.feature.kind) ? "Junction" : "Centre")+" XYZ  /  mm     "+(pane.feature.centre_mm || []).map(v=>Number(v.toFixed(3))).join("   ")
                        font.pixelSize: 12
                    }
                }
            }
            ColumnLayout {
                visible: pane.bore>0; Layout.fillWidth: true; spacing: 8
                Heading { text: "Bore function from drawing" }
                Pick {
                    objectName: "boreRole"; Accessible.name: "Bore function"
                    model: ["Plain or unassigned","Fluid port","Internal thread","Bearing seat"]
                    readonly property var codes: ["plain","port","thread","seat"]
                    currentIndex: codes.indexOf(pane.role)
                    onActivated: i => pane.shop.featureEdit(pane.bore,"role",codes[i])
                }
                FeatureField {
                    visible: pane.role!=="plain"
                    shop: pane.shop; title: ""; field: "drawing"; hint: "Part drawing and revision"
                }
                ColumnLayout {
                    visible: pane.role==="thread"; Layout.fillWidth: true; spacing: 7
                    Heading { text: "Metric cutting tap  /  mm" }
                    Pick {
                        objectName: "tapSize"; Accessible.name: "Metric cutting tap"
                        model: ["Choose nominal size and pitch",...pane.shop.taps]
                        currentIndex: pane.shop.taps.indexOf(pane.call.tap || "")+1
                        onActivated: i => pane.shop.featureEdit(pane.bore,"tap",i ? model[i] : "")
                    }
                    Field { title: "Full thread length"; field: "engagement" }
                    Field { visible: pane.blind; title: "Axial tap lead"; field: "chamfer" }
                    Field { visible: pane.blind; title: "Bottom clearance"; field: "clearance" }
                    Field { visible: pane.blind; title: "Drill point height"; field: "point" }
                }
                ColumnLayout {
                    visible: pane.role==="seat"; Layout.fillWidth: true; spacing: 7
                    Heading { text: "Diameter limits  /  mm" }
                    Field { title: "Seat minimum"; field: "seat_min" }
                    Field { title: "Seat maximum"; field: "seat_max" }
                    Field { title: "Bearing OD minimum"; field: "od_min" }
                    Field { title: "Bearing OD maximum"; field: "od_max" }
                    Pick {
                        objectName: "requiredFit"; Accessible.name: "Required fit"
                        model: ["Evaluate fit","Require clearance","Require interference"]
                        readonly property var codes: ["check","clearance","interference"]
                        currentIndex: codes.indexOf(pane.call.fit || "check")
                        onActivated: i => pane.shop.featureEdit(pane.bore,"fit",codes[i])
                    }
                }
            }
            Heading { text: "Tool check  /  "+pane.work.setup.name; visible: toolFields.visible }
            ColumnLayout {
                id: toolFields
                Layout.fillWidth: true; spacing: 7
                visible: implicitHeight>0
                ToolValue { visible: pane.bore>0 && !(pane.work.result.tube?.selected && pane.work.result.tube?.eligible); title: "Available drill L/D"; field: "ld" }
                ToolValue { visible: pane.bore>0 && pane.role==="seat"; title: "Process band / mm"; field: "seat_band" }
                ToolValue { visible: pane.feature.kind==="corner" && pane.work.values.process!=="turn"; title: "End mill Ø / mm"; field: "end_mill" }
                ToolValue { visible: pane.feature.kind==="groove" && pane.work.values.process!=="mill"; title: "Insert width / mm"; field: "insert_width" }
                ToolValue { visible: pane.feature.kind==="groove" && pane.work.values.process!=="mill"; title: "Radial reach / mm"; field: "insert_depth" }
                ToolValue { visible: pane.feature.kind==="countersink"; title: "Included angle / °"; field: "sink_angle" }
                ToolValue { visible: pane.feature.kind==="counterbore"; title: "Cutter Ø / mm"; field: "counterbore" }
            }
            Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: "#DAE7EF" }
            Heading {
                color: pane.highlight; objectName: "featureOutcome"
                text: pane.feature.status==="blocked" ? "Conflict with selected setup" :
                      pane.feature.status==="review" ? "Check before machining" : "Measured geometry"
            }
            Note { text: pane.feature.detail || ""; visible: !!text }
            Note { text: pane.feature.operation || "" }
            SmallButton {
                visible: !!pane.feature.source
                text: pane.feature.tap_drill_mm || pane.role==="thread" ? "Cutting tap guide ↗" : "Tooling reference ↗"
                onClicked: Qt.openUrlExternally(pane.feature.source)
            }
            Note {
                text: "Tool entries apply to this part, workshop, route and axis. Full bore walls and recesses may belong to the same hole."
                font.pixelSize: 12
            }
        }
    }
}
