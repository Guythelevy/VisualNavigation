# Low-altitude localization · literature and platform choice

The target is a geographic coordinate per image. Relative motion alone leaves the global origin and heading unresolved. An earlier geotagged flight supplies anchors. Separate the question “which stretch of the route?” from “where does this pixel land?”

| Work and implementation | Contribution | Decision for this exercise |
|---|---|---|
| Sarlin et al., [Hierarchical Localization](https://arxiv.org/abs/1812.03506) · [hloc](https://github.com/cvg/Hierarchical-Localization) | Retrieves candidate images before geometric localization in a 3D map. | Use the two-stage design. Full structure from motion is attractive for buildings but needs reconstruction and accurate registration. |
| Keetha et al., [AnyLoc](https://arxiv.org/abs/2308.00688) · [code](https://github.com/AnyLoc/AnyLoc) | Aggregates self-supervised features for place recognition across environments. | Replace normalized thumbnails when scenes vary. Test top-k recall on overlapping flights before changing the geometric solver. A retrieval hit alone provides no exact centre pixel coordinate. |
| Lindenberger et al., [LightGlue, ICCV 2023](https://arxiv.org/abs/2306.13643) · [code](https://github.com/cvg/LightGlue) | Adaptive sparse correspondence estimation from local features. | Candidate upgrade for changed viewpoints. Use a supported extractor such as SuperPoint. Rebuild reference descriptors and retain geometric rejection. |
| Edstedt et al., [RoMa, CVPR 2024](https://arxiv.org/abs/2305.15404) · [code](https://github.com/Parskatt/RoMa) | Dense matching for difficult image pairs. | Compare on failures involving strong viewpoint changes. Measure memory and tail latency before deployment. Dense correspondences still mix roofs and roads. |
| [UAV-VisLoc, 2024](https://arxiv.org/abs/2405.11936) · [dataset](https://github.com/IntelliSensing/UAV-VisLoc) | Drone imagery, satellite maps and centre coordinates. | Useful external check of centre estimation. Satellite-to-oblique matching is a different domain from repeated aerial video. |
| [Game4Loc, AAAI 2025](https://arxiv.org/abs/2409.16925) · [GTA-UAV code](https://github.com/Yux1angJi/GTA-UAV) | Uses simulated UAV views for drone geo-localization. | Motivates controlled tests across angle and height. Synthetic success cannot establish field performance. |

**Platform decision.** Choose [OpenCV](https://github.com/opencv/opencv) for a CPU baseline. The adaptation projects ORB points to metric coordinates and uses robust similarity estimation to produce two geographic outputs. This is original application code using library functions, with no upstream fork. [DJI SRT Viewer](https://github.com/JuanIrache/dji-srt-viewer) is useful for visually auditing tracks. Its purpose is log visualization. It cannot supply visual pose from a new GNSS-free frame.

The choice reflects installation cost, interpretability and matched-altitude assumptions. No head-to-head performance ranking was measured. For a fair comparison hold the map and test interval fixed, vary one stage at a time, and record retrieval recall, coverage, error percentiles, compute time and hardware.
