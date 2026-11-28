# FreeMoCap Integration (`integrations/freemocap`)

Processes video/image frames or synthetic articulated sequences via `dos_storycraft.integrations.extract_pose_landmarks` (MediaPipe / OpenCV) into FreeMoCap-compatible JSON and `.bvh` skeletal motion capture files.

## Supported Operations
- `extract_pose_sequence`: Extracts pose keypoints and exports `freemocap_session.json` + `motion_capture.bvh`.
- `generate_mocap_bvh`: Generates synthetic articulated actor frames and exports BVH + JSON.
- `process_video_to_bvh`: Extracts skeletal motion from an input video/image path into BVH + JSON.
