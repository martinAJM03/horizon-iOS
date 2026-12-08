"""Guard the scene adoption required to launch SDK-27 builds on iPadOS 27, and the second scene AirPlay needs."""
import plistlib
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class IOSSceneManifestTests(unittest.TestCase):
    def test_game_uses_one_programmatic_window_scene(self):
        with (ROOT / "packaging/ios/GameInfo.plist").open("rb") as source:
            info = plistlib.load(source)
        manifest = info["UIApplicationSceneManifest"]
        # A second scene is what the external display role below asks for; UIKit creates none while this is
        # false, so AirPlay would silently fall back to mirroring the phone.
        self.assertIs(manifest["UIApplicationSupportsMultipleScenes"], True)
        configs = manifest["UISceneConfigurations"]["UIWindowSceneSessionRoleApplication"]
        self.assertEqual(len(configs), 1)
        self.assertEqual(configs[0]["UISceneClassName"], "UIWindowScene")
        self.assertEqual(configs[0]["UISceneDelegateClassName"], "WinitSceneDelegate")
        self.assertNotIn("UISceneStoryboardFile", configs[0])
        self.assertEqual(info["MinimumOSVersion"], "16.0")

    def test_plist_delegate_matches_registered_backend_class(self):
        with (ROOT / "packaging/ios/GameInfo.plist").open("rb") as source:
            config = plistlib.load(source)["UIApplicationSceneManifest"]["UISceneConfigurations"]["UIWindowSceneSessionRoleApplication"][0]
        backend = (ROOT / "third_party/winit/src/platform_impl/ios/scene.rs").read_text()
        self.assertIn(f'const NAME: &\'static str = "{config["UISceneDelegateClassName"]}";', backend)

    def test_airplay_scene_names_the_registered_delegate(self):
        with (ROOT / "packaging/ios/GameInfo.plist").open("rb") as source:
            configs = plistlib.load(source)["UIApplicationSceneManifest"]["UISceneConfigurations"]
        config = configs["UIWindowSceneSessionRoleExternalDisplayNonInteractive"][0]
        self.assertEqual(config["UISceneClassName"], "UIWindowScene")
        self.assertEqual(config["UISceneConfigurationName"], "AirPlay")
        # Unique names, or iOS cannot tell the phone's configuration from the display's.
        phone = configs["UIWindowSceneSessionRoleApplication"][0]["UISceneConfigurationName"]
        self.assertNotEqual(config["UISceneConfigurationName"], phone)
        # The class is defined in Rust, and made known before the event loop (horizon_airplay::register).
        airplay = (ROOT / "crates/horizon-airplay/src/lib.rs").read_text()
        self.assertIn(f'#[name = "{config["UISceneDelegateClassName"]}"]', airplay)

    def test_sdk_27_builds_register_the_scene_accessory(self):
        # iOS 27 offers the external display only to a registered noninteractive scene accessory; the plist
        # role alone leaves the phone mirroring. The registration is triggered by the mirror itself
        # (`UIScreen.isCaptured`), so it needs neither the SDK version nor a scene that already exists.
        airplay = (ROOT / "crates/horizon-airplay/src/lib.rs").read_text()
        self.assertIn("externalNonInteractiveSceneAccessoryWithConfiguration:", airplay)
        self.assertIn("registerSceneAccessory:", airplay)
        self.assertIn("isCaptured", airplay)


if __name__ == "__main__":
    unittest.main()
