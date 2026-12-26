pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Controls

// Project the model axes through the very same camera as the inspection rays.
Item {
    id: axes
    required property SolidView viewport
    readonly property vector3d eye: viewport.across.crossProduct(viewport.vertical)
    width: 88; height: 88
    Repeater {
        model: 3
        Item {
            id: axis
            required property int index
            readonly property vector3d direction: Qt.vector3d(index===0 ? 1 : 0,index===1 ? 1 : 0,index===2 ? 1 : 0)
            readonly property color ink: ["#FFA38C","#80E3B4","#87CCFF"][index]
            readonly property real dx: 30*direction.dotProduct(axes.viewport.across)
            readonly property real dy: -30*direction.dotProduct(axes.viewport.vertical)
            x: 44; y: 44; z: direction.dotProduct(axes.eye)
            Rectangle {
                height: 2; y: -1; width: Math.hypot(axis.dx,axis.dy)
                color: axis.ink; transformOrigin: Item.Left
                rotation: Math.atan2(axis.dy,axis.dx)*180/Math.PI
            }
            Button {
                id: handle
                objectName: "axis"+text
                width: 20; height: 20; x: axis.dx-10; y: axis.dy-10
                text: ["X","Y","Z"][axis.index]
                Accessible.name: "View along "+text+" axis"
                ToolTip.text: "Look from "+(axis.z>.999 ? "−" : "+")+text
                ToolTip.visible: hovered; ToolTip.delay: 400
                onClicked: {
                    const side=axis.z>.999 ? -1 : 1
                    if (axis.index===0) axes.viewport.camera(0,90*side)
                    else if (axis.index===1) axes.viewport.camera(side>0 ? 0 : 180,0)
                    else axes.viewport.camera(90*side,0)
                }
                contentItem: Text {
                    text: handle.text; font.bold: true; font.pixelSize: 11
                    color: "#0E2D40"; horizontalAlignment: Text.AlignHCenter; verticalAlignment: Text.AlignVCenter
                }
                background: Rectangle {
                    radius: 10; color: handle.hovered || handle.visualFocus ? "white" : axis.ink
                    border.color: "#18394D"
                }
            }
        }
    }
}
