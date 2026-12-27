pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: card
    required property var shop
    readonly property var work: shop.state
    readonly property var r: work.result
    readonly property bool blocked: r.status==="blocked"
    readonly property bool matched: r.status==="screened"
    readonly property color accent: blocked || !!work.invalid ? "#A73824" : matched ? "#00736B" : "#885009"
    readonly property bool small: height<680
    property int tab: 0
    readonly property var selectedFeature: tab===2 ? inspector.feature : tab===3 ? accessPane.selected : ({})
    readonly property var overlay: tab===3 ? accessPane.row.frame || [0] : [0]
    onTabChanged: scroll.contentItem.contentY=0
    radius: 10; color: "white"; border.color: "#D4E1E7"
    function mass(kg) {
        return kg==null ? "—" : kg>=1 ? kg.toFixed(3)+" kg" : (kg*1000).toFixed(2)+" g"
    }
    component Line: RowLayout {
        id: line
        required property string title
        required property string reading
        Layout.fillWidth: true; spacing: 4
        Label { text: line.title; color: "#506B7E"; font.pixelSize: 13; Layout.fillWidth: true }
        Label { text: line.reading; color: "#17384C"; font.pixelSize: 14; font.weight: Font.DemiBold }
    }
    component Note: Label {
        Layout.fillWidth: true; color: "#405D70"; font.pixelSize: 13; wrapMode: Text.Wrap
        textFormat: Text.PlainText; lineHeight: 1.15
    }
    component Topic: Label {
        Layout.fillWidth: true; color: "#213F53"; font.pixelSize: 14; font.weight: Font.DemiBold
        wrapMode: Text.Wrap; textFormat: Text.PlainText
    }
    component Rule: Rectangle { Layout.fillWidth: true; implicitHeight: 1; color: "#DDE7EC" }
    ColumnLayout {
        anchors.fill: parent; anchors.margins: card.small ? 14 : 17
        spacing: card.small ? 8 : 11
        Label { text: "Feasibility"; color: "#112F43"; font.pixelSize: 19; font.weight: Font.DemiBold }
        Rectangle {
            Layout.fillWidth: true; radius: 6; implicitHeight: 35
            color: card.blocked || !!card.work.invalid ? "#FBE6DE" : card.matched ? "#DCF5EF" : "#FFF1DA"
            Row {
                x: 10; anchors.verticalCenter: parent.verticalCenter; spacing: 8
                Rectangle { width: 8; height: 8; radius: 4; anchors.verticalCenter: parent.verticalCenter; color: card.accent }
                Label {
                    objectName: "machiningStatus"; color: card.accent; font.pixelSize: 14; font.weight: Font.DemiBold
                    text: card.work.invalid ? "Check inputs" : card.r.title || ""
                }
            }
        }
        Note { visible: !!card.work.invalid; color: card.accent; text: card.work.invalid }
        Choices {
            objectName: "reviewPage"; Layout.fillWidth: true
            options: ["Checks","Tools",width<318 ? "Features" : "Features "+(card.r.features || []).length,"Access"]
            current: card.tab
            onChosen: i => {
                if (i===3 && card.tab===2 && inspector.bore>0)
                    accessPane.index=inspector.bore-1
                if (i===2 && card.tab===3 && accessPane.row.number)
                    inspector.index=accessPane.row.number-1
                card.tab=i
            }
        }
        Note { text: card.work.featureError; visible: !!text; color: "#A73824" }
        AccessReview {
            id: accessPane; visible: card.tab===3 && !card.work.invalid
            shop: card.shop; small: card.small; Layout.fillWidth: true; Layout.fillHeight: true
        }
        FeatureInspector {
            id: inspector; visible: card.tab===2 && !card.work.invalid
            shop: card.shop; Layout.fillWidth: true; Layout.fillHeight: true
        }
        ColumnLayout {
            visible: card.tab<2 && !card.work.invalid; Layout.fillWidth: true; Layout.fillHeight: true
            spacing: card.small ? 8 : 11
            ColumnLayout {
                Layout.fillWidth: true; spacing: 4
                Note { text: card.work.values.process==="mill" ? "Minimum block  ·  "+(card.r.axes || []).join(" × ") : "Minimum round blank  ·  Ø × length" }
                Topic { objectName: "minimumBlank"; text: card.r.minimum || ""; font.pixelSize: 18 }
                Note { text: "Selected stock   "+(card.r.stock || ""); visible: card.r.minimum!==card.r.stock }
            }
            Rule {}
            Line {
                visible: card.r.tube?.saved_pct!=null
                title: "Solid bar equivalent"; reading: card.mass(card.r.tube?.solid_mass_kg)
            }
            Line {
                visible: card.r.tube?.saved_pct!=null
                title: "Volume saved"; reading: (card.r.tube?.saved_pct || 0).toFixed(1)+"%"
            }
            Line { title: "Blank mass"; reading: card.mass(card.r.mass_kg) }
            Line { title: "Finished mass"; reading: card.mass(card.r.part_kg) }
            Line { title: "Material retained"; reading: card.r.utilisation_pct==null ? "—" : card.r.utilisation_pct.toFixed(1)+"%" }
            Line { title: "Material cost"; reading: card.r.cost_gbp==null ? "—" : "£"+card.r.cost_gbp.toFixed(2) }
            ScrollView {
                id: scroll
                Layout.fillWidth: true; Layout.fillHeight: true; clip: true
                contentWidth: availableWidth; ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
                ColumnLayout {
                    width: scroll.availableWidth-8; spacing: 10
                    ColumnLayout {
                        visible: card.tab===0; Layout.fillWidth: true; spacing: 10
                        Repeater {
                            model: card.r.blockers || []
                            Note { required property string modelData; color: "#A13824"; font.weight: Font.DemiBold; text: modelData }
                        }
                        Repeater {
                            model: card.r.notes || []
                            RowLayout {
                                Layout.fillWidth: true; spacing: 8; required property string modelData
                                Rectangle { width: 5; height: 5; radius: 3; Layout.alignment: Qt.AlignTop; Layout.topMargin: 6; color: "#C27C1C" }
                                Note { text: parent.modelData }
                            }
                        }
                        Note { visible: card.matched; color: "#00736B"; text: "The selected envelope and recognised features pass the entered checks." }
                        Rule {}
                        Topic { text: "Planning assumptions" }
                        Repeater { model: card.r.assumptions || []; Note { required property string modelData; text: modelData; font.pixelSize: 12 } }
                    }
                    ColumnLayout {
                        visible: card.tab===1; Layout.fillWidth: true; spacing: 10
                        Repeater {
                            model: card.r.tools || []
                            ColumnLayout {
                                required property var modelData; Layout.fillWidth: true; spacing: 3
                                Topic { text: parent.modelData.name }
                                Note { text: parent.modelData.detail }
                            }
                        }
                        Rule {}
                        Topic { text: "Suggested sequence" }
                        Repeater {
                            model: card.r.operations || []
                            Note { required property string modelData; required property int index; text: (index+1)+".  "+modelData }
                        }
                    }
                }
            }
            Rule {}
            Note { text: "Geometry screen only. Confirm tooling, tolerances and workholding before cutting."; font.pixelSize: 12 }
        }
        Item { visible: !!card.work.invalid; Layout.fillHeight: true }
    }
}
