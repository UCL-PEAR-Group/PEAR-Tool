pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: panel
    required property var shop
    readonly property var raw: shop.state.values
    readonly property bool mill: raw.process==="mill"
    readonly property bool turn: raw.process==="turn"
    readonly property string u: raw.axis==="X" ? "Y" : "X"
    readonly property string v: raw.axis==="Z" ? "Y" : "Z"
    readonly property bool small: height<680
    property int tab: 0
    radius: 10; color: "#FFFFFF"; border.color: "#D4E1E7"

    component Caption: Label {
        Layout.fillWidth: true; font.pixelSize: 12; color: "#4C687E"
        wrapMode: Text.Wrap; lineHeight: 1.2
    }
    component SectionTitle: Label {
        Layout.fillWidth: true; font.pixelSize: 12; color: "#345C74"
        font.weight: Font.DemiBold; font.letterSpacing: .55
    }
    component Entry: RowLayout {
        id: row
        required property string title
        required property string keyName
        property string hint: ""
        spacing: 6; Layout.fillWidth: true
        Label {
            Layout.fillWidth: true; text: row.title; color: "#304E61"; font.pixelSize: 13
            wrapMode: Text.Wrap
        }
        ShopField {
            shop: panel.shop; field: row.keyName; placeholderText: row.hint
            Accessible.name: row.title+" in millimetres"
            Layout.preferredWidth: panel.width<310 ? 88 : 100
        }
    }
    ColumnLayout {
        anchors.fill: parent; anchors.margins: panel.small ? 14 : 17
        spacing: panel.small ? 9 : 13
        Label { text: "Machining setup"; color: "#112F43"; font.pixelSize: 19; font.weight: Font.DemiBold }
        Choices {
            Layout.fillWidth: true; objectName: "route"
            options: ["Mill","Turn","Turn + mill"]
            current: ["mill","turn","turn_mill"].indexOf(panel.raw.process)
            onChosen: i => panel.shop.edit("process",["mill","turn","turn_mill"][i])
        }
        RowLayout {
            Layout.fillWidth: true
            Label { Layout.fillWidth: true; color: "#304E61"; text: panel.mill ? "Setup axis" : "Spindle axis"; font.pixelSize: 13 }
            Choices {
                objectName: "setupAxis"; Layout.preferredWidth: 138
                options: ["X","Y","Z"]; current: options.indexOf(panel.raw.axis)
                onChosen: i => panel.shop.edit("axis",options[i])
            }
        }
        Caption {
            text: panel.mill ? "Rectangular stock. Length follows "+panel.raw.axis+"." :
                  panel.turn ? "Round stock on a conventional lathe." : "Round stock with a second setup for milling."
        }
        Choices {
            objectName: "limits"; Layout.fillWidth: true; current: panel.tab
            options: ["Blank","Machine limits"]; onChosen: i => panel.tab=i
        }
        ScrollView {
            id: scroll
            Layout.fillWidth: true; Layout.fillHeight: true; clip: true
            contentWidth: availableWidth; ScrollBar.horizontal.policy: ScrollBar.AlwaysOff
            ColumnLayout {
                width: scroll.availableWidth-6; spacing: panel.small ? 7 : 10
                ColumnLayout {
                    visible: panel.tab===0; Layout.fillWidth: true; spacing: panel.small ? 7 : 10
                    SectionTitle { text: "ALLOWANCES   /   mm" }
                    Entry { title: panel.mill ? "Per side" : "Radial"; keyName: "allowance" }
                    Entry { title: "Per end"; keyName: "end" }
                    Entry { title: "Extra for holding"; keyName: "grip" }
                    Caption { text: "Editable examples. Extra length applies once at the −"+panel.raw.axis+" end." }
                    SectionTitle { text: "AVAILABLE BLANK   /   mm"; Layout.topMargin: 5 }
                    Entry { visible: panel.mill; title: "Width  ·  "+panel.u; keyName: "stock_u"; hint: "Auto" }
                    Entry { visible: panel.mill; title: "Height  ·  "+panel.v; keyName: "stock_v"; hint: "Auto" }
                    Entry { visible: !panel.mill; title: "Diameter"; keyName: "stock_diameter"; hint: "Auto" }
                    Entry { title: "Length  ·  "+panel.raw.axis; keyName: "stock_length"; hint: "Auto" }
                    Caption { text: "Leave a field blank to use its calculated minimum. Enter a size to test actual stock." }
                }
                ColumnLayout {
                    visible: panel.tab===1; Layout.fillWidth: true; spacing: panel.small ? 7 : 10
                    SectionTitle { text: "USABLE ENVELOPE   /   mm" }
                    Entry { visible: !panel.turn; title: "Mill width  ·  "+panel.u; keyName: "limit_u"; hint: "Unknown" }
                    Entry { visible: !panel.turn; title: "Mill height  ·  "+panel.v; keyName: "limit_v"; hint: "Unknown" }
                    Entry { visible: !panel.mill; title: "Lathe diameter"; keyName: "limit_diameter"; hint: "Unknown" }
                    Entry { title: "Length  ·  "+panel.raw.axis; keyName: "limit_length"; hint: "Unknown" }
                    Caption {
                        text: "Allow for fixtures and tool clearances."+
                              (!panel.mill && !panel.turn ? " Use the shorter working length of the two machines." : "")
                    }
                    SectionTitle { text: "BORING & DRILLING   /   mm"; Layout.topMargin: 5 }
                    Entry { title: "One-side reach"; keyName: "limit_reach"; hint: "Unknown" }
                    Entry { title: "Largest drill Ø"; keyName: "limit_tool_diameter"; hint: "Unknown" }
                    Caption { text: "Limits apply to the selected solid. Confirm tool access and holding with the workshop." }
                }
            }
        }
    }
}
