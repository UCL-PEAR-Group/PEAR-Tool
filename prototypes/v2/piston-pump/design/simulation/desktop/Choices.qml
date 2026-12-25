pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Rectangle {
    id: choices
    required property var options
    required property int current
    signal chosen(int index)
    implicitWidth: 270; implicitHeight: 34
    color: "#EDF2F5"; radius: 7
    RowLayout {
        anchors.fill: parent; anchors.margins: 3; spacing: 2
        Repeater {
            model: choices.options
            Button {
                id: choice
                required property int index
                required property string modelData
                objectName: choices.objectName + index
                readonly property bool active: choices.current === index
                Accessible.checkable: true
                Accessible.checked: active
                text: modelData
                Layout.fillHeight: true; Layout.fillWidth: true; Layout.preferredWidth: 1
                onClicked: choices.chosen(index)
                contentItem: Text {
                    text: choice.text; font.pixelSize: 13; font.weight: Font.DemiBold
                    horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                    color: choice.active ? "#006B64" : "#496072"
                }
                background: Rectangle {
                    radius: 5
                    color: choice.active ? "#FFFFFF" : choice.hovered ? "#E0E9EE" : "transparent"
                    border.width: 1
                    border.color: choice.visualFocus ? "#02867B" : choice.active ? "#C4D6DD" : "transparent"
                }
            }
        }
    }
}
