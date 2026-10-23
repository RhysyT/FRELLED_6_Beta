# Advanced camera/animation control

This panel works partially in tandem with the "Figure setup" panel. Once you've created an initial camera using those controls, the options here allow for more advanced controls, including rendering basic turntable-style animations.

## Camera controls

The Alt/Az sliders set the altitude (typically, where 0.0 is looking directly at the plane of the sky, and 90.0 is looking directly at the RA-spectral axis) and azimuth of the camera.

The "Camera target position" sliders set the position of the camera's viewing target. By default, this will be the center of the selected region. The units are Blender coordinates, which are equivalent but not equal to FITS pixels. The best approach here is to play with the sliders and see what happens.

The "Orthographic/Perspective" toggles the display of a camera with and without perspective. Orthographic cameras are useful for creating views rendered directly from a major projection, e.g. in the default setup, the camera will give a perfect view of the sky coordinates. Switching to perspective mode will account for the perspective when drawing the view. It will also switch the "FOV" setting in the "Figure setup" panel to use degrees.

The "Distance" slider controls how far the camera is from its viewing target. The effects of this are most obvious in perspective mode : alter the slider to see the effects of zooming in and out.

Adjusting "Distance" doesn't do much in orthographic mode since the camera's distance doesn't really matter. You may, however, see the effects of Blender's distance clipping when you change the distance of an orthographic camera. Distance clipping is handled automatically by FRELLED to prevent rendering artifacts (objects which are too close and/or far away are "clipped" from the view), which works well in perspective mode. If any clipping appears in orthographic mode, try adjusting the "Distance" slider.

## Animation controls

Here you can set up and render "turntable" animations in which the camera is smoothly rotated around its own viewing target.

"Frames/turn" sets the number of frames in one rotation. Typically, and here by default, an animation is played at 25 frames per second, so 250 frames would mean ten seconds of playback for one complete rotation. Rendering speed is generally fast (~1 second or so per frame) but depends on the data size, complexity, number of objects in the scene, and image size. Set this to zero to disable rotation and enable direct use of the alt/az and target position controls.

"Start" and "End" control which frames of the animation to begin and end when recording (i.e. rendering) the images, inclusive. You can control whether to render an image sequence (e.g. Image_001.png, Image_002.png, ...) or a ready-compiled MP4 movie in the "Movie location" file browser. Image sequences allow you to resume rendering in the event of an interruption : simply set the "Start" frame to the point of the interruption and press "Render camera animation". You'll have to compile the image sequence into a movie yourself.