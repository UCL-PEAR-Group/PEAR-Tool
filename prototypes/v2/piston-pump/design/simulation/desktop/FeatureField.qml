pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

RowLayout {
    id: row
    required property var shop
    required property string title
    required property string field
    property int bore: 0
    property bool tool: false
    property string hint: ""
    readonly property var raw: shop.state.featureInputs
    readonly property var values: tool ? (shop.state.result.tool_inputs || {}) :
                                  bore>0 ? (raw.bores[String(bore)] || {}) : raw
    Layout.fillWidth: true; spacing: 6
    Label {
        visible: !!row.title; text: row.title; wrapMode: Text.Wrap
        Layout.fillWidth: true; font.pixelSize: 13; color: "#304E61"
    }
    TextField {
        id: entry
        objectName: "feature-"+row.field
        Accessible.name: row.title || row.hint
        Layout.fillWidth: !row.title; Layout.preferredWidth: row.title ? 94 : 110
        text: row.values[row.field] || ""
        onTextEdited: row.shop.featureEdit(row.bore,row.field,text)
        onAccepted: nextItemInFocusChain().forceActiveFocus(Qt.TabFocusReason)
        selectByMouse: true; maximumLength: 80; implicitHeight: 32
        horizontalAlignment: row.title ? Text.AlignRight : Text.AlignLeft
        color: "#075C8C"; placeholderTextColor: "#547487"; font.pixelSize: 13
        placeholderText: row.hint; leftPadding: 8; rightPadding: 8
        background: Rectangle {
            radius: 5; color: entry.activeFocus ? "#FFFFFF" : "#F1F7FB"
            border.color: entry.activeFocus ? "#00877B" : "#CEDFEA"
        }
    }
}
