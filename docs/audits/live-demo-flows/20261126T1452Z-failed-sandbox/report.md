# Real demo browser observations

Run UTC: 2026-11-26T14:52:04Z. Code: `d591bb9578c95e9d85fb3720180cc724bea0123d`.

Completed flow/card checks: 0/0. All required phases and cleanup complete: False.

Error: TargetClosedError: BrowserType.launch: Target page, context or browser has been closed
Browser logs:

<launching> /Users/nagimov-timur/Library/Caches/ms-playwright/chromium_headless_shell-1248/chrome-headless-shell-mac-arm64/chrome-headless-shell --disable-field-trial-config --disable-background-networking --disable-background-timer-throttling --disable-backgrounding-occluded-windows --disable-back-forward-cache --disable-breakpad --disable-component-extensions-with-background-pages --disable-component-update --no-default-browser-check --disable-default-apps --disable-dev-shm-usage --disable-edgeupdater --disable-extensions --disable-features=AvoidUnnecessaryBeforeUnloadCheckSync,DestroyProfileOnBrowserClose,HttpsUpgrades,HttpsFirstBalancedModeAutoEnable,LensOverlay,MediaRouter,PaintHolding,ThirdPartyStoragePartitioning,AvoidCorsURLLoaderRestartOnRedirect,TcpPortRandomizationWin,OptimizationHints,NetworkTimeServiceQuerying,AimEnabled,PreconnectToSearch,msForceBrowserSignIn,msEdgeUpdateLaunchServicesPreferredVersion --enable-features=CDPScreenshotNewSurface,SkipListAccountsWithoutGaiaCookies --allow-pre-commit-input --disable-hang-monitor --disable-ipc-flooding-protection --disable-popup-blocking --disable-prompt-on-repost --disable-renderer-backgrounding --disable-updater-scheduler --force-color-profile=srgb --metrics-recording-only --no-first-run --password-store=basic --use-mock-keychain --no-service-autorun --disable-search-engine-choice-screen --unsafely-disable-devtools-self-xss-warnings --enable-unsafe-swiftshader --edge-skip-compat-layer-relaunch --disable-stack-profiler --disable-infobars --disable-sync --do-not-de-elevate --headless --hide-scrollbars --mute-audio --blink-settings=primaryHoverType=2,availableHoverTypes=2,primaryPointerType=4,availablePointerTypes=4 --no-sandbox --user-data-dir=/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1165-e2-a1/.agflow/run/tmp/playwright_chromiumdev_profile-OwDsiL --remote-debugging-pipe --no-startup-window
<launched> pid=80949
[pid=80949][err] [1126/175239.117655:ERROR:base/power_monitor/thermal_state_observer_mac.mm:122] ThermalStateObserverMac unable to register to power notifications. Result: 9
[pid=80949][err] [1126/175239.136354:ERROR:net/dns/dns_config_service_posix.cc:139] DNS config watch failed to start.
[pid=80949][err] [1126/175239.145907:FATAL:base/apple/mach_port_rendezvous_mac.cc:159] Check failed: kr == KERN_SUCCESS. bootstrap_check_in org.chromium.Chromium.MachPortRendezvousServer.80949: Permission denied (1100)
Call log:
  - <launching> /Users/nagimov-timur/Library/Caches/ms-playwright/chromium_headless_shell-1248/chrome-headless-shell-mac-arm64/chrome-headless-shell --disable-field-trial-config --disable-background-networking --disable-background-timer-throttling --disable-backgrounding-occluded-windows --disable-back-forward-cache --disable-breakpad --disable-component-extensions-with-background-pages --disable-component-update --no-default-browser-check --disable-default-apps --disable-dev-shm-usage --disable-edgeupdater --disable-extensions --disable-features=AvoidUnnecessaryBeforeUnloadCheckSync,DestroyProfileOnBrowserClose,HttpsUpgrades,HttpsFirstBalancedModeAutoEnable,LensOverlay,MediaRouter,PaintHolding,ThirdPartyStoragePartitioning,AvoidCorsURLLoaderRestartOnRedirect,TcpPortRandomizationWin,OptimizationHints,NetworkTimeServiceQuerying,AimEnabled,PreconnectToSearch,msForceBrowserSignIn,msEdgeUpdateLaunchServicesPreferredVersion --enable-features=CDPScreenshotNewSurface,SkipListAccountsWithoutGaiaCookies --allow-pre-commit-input --disable-hang-monitor --disable-ipc-flooding-protection --disable-popup-blocking --disable-prompt-on-repost --disable-renderer-backgrounding --disable-updater-scheduler --force-color-profile=srgb --metrics-recording-only --no-first-run --password-store=basic --use-mock-keychain --no-service-autorun --disable-search-engine-choice-screen --unsafely-disable-devtools-self-xss-warnings --enable-unsafe-swiftshader --edge-skip-compat-layer-relaunch --disable-stack-profiler --disable-infobars --disable-sync --do-not-de-elevate --headless --hide-scrollbars --mute-audio --blink-settings=primaryHoverType=2,availableHoverTypes=2,primaryPointerType=4,availablePointerTypes=4 --no-sandbox --user-data-dir=/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1165-e2-a1/.agflow/run/tmp/playwright_chromiumdev_profile-OwDsiL --remote-debugging-pipe --no-startup-window
  - <launched> pid=80949
  - [pid=80949][err] [1126/175239.117655:ERROR:base/power_monitor/thermal_state_observer_mac.mm:122] ThermalStateObserverMac unable to register to power notifications. Result: 9
  - [pid=80949][err] [1126/175239.136354:ERROR:net/dns/dns_config_service_posix.cc:139] DNS config watch failed to start.
  - [pid=80949][err] [1126/175239.145907:FATAL:base/apple/mach_port_rendezvous_mac.cc:159] Check failed: kr == KERN_SUCCESS. bootstrap_check_in org.chromium.Chromium.MachPortRendezvousServer.80949: Permission denied (1100)
  - [pid=80949] <gracefully close start>
  - [pid=80949] <kill>
  - [pid=80949] <will force kill>
  - [pid=80949] exception while trying to kill process: Error: kill EPERM
  - [pid=80949] <process did exit: exitCode=null, signal=SIGTRAP>
  - [pid=80949] starting temporary directories cleanup
  - [pid=80949] finished temporary directories cleanup
  - [pid=80949] <gracefully close end>
.

These counts concern browser integration, not overall search relevance or SKU suitability.

| View | Query | Cards | First product | Section | Constraints |
|---|---|---:|---|---|---|

Invalid/missing observations:
- flow ('desktop', '365'): expected once, recorded 0
- flow ('desktop', 'AnyDesk Solo на 3 пользователя'): expected once, recorded 0
- flow ('desktop', 'Microsoft Office для дома и бизнеса'): expected once, recorded 0
- flow ('desktop', 'anydesk'): expected once, recorded 0
- flow ('desktop', 'astra linux'): expected once, recorded 0
- flow ('desktop', 'kaspersky small office security'): expected once, recorded 0
- flow ('desktop', 'max patrol'): expected once, recorded 0
- flow ('desktop', 'антивирус на 17 устройств на 2 года'): expected once, recorded 0
- flow ('desktop', 'кибер бэкап'): expected once, recorded 0
- flow ('desktop', 'крипто про csp 4.0 на 2 года'): expected once, recorded 0
- flow ('desktop', 'крипто про csp 5.0'): expected once, recorded 0
- flow ('desktop', 'межгалактический чайник из мармелада'): expected once, recorded 0
- flow ('desktop', 'мтс'): expected once, recorded 0
- flow ('desktop', 'офис на 13 человек на линуксе'): expected once, recorded 0
- flow ('desktop', 'сканер-вс'): expected once, recorded 0
- flow ('mobile', '365'): expected once, recorded 0
- flow ('mobile', 'AnyDesk Solo на 3 пользователя'): expected once, recorded 0
- flow ('mobile', 'Microsoft Office для дома и бизнеса'): expected once, recorded 0
- flow ('mobile', 'anydesk'): expected once, recorded 0
- flow ('mobile', 'astra linux'): expected once, recorded 0
- flow ('mobile', 'kaspersky small office security'): expected once, recorded 0
- flow ('mobile', 'max patrol'): expected once, recorded 0
- flow ('mobile', 'антивирус на 17 устройств на 2 года'): expected once, recorded 0
- flow ('mobile', 'кибер бэкап'): expected once, recorded 0
- flow ('mobile', 'крипто про csp 4.0 на 2 года'): expected once, recorded 0
- flow ('mobile', 'крипто про csp 5.0'): expected once, recorded 0
- flow ('mobile', 'межгалактический чайник из мармелада'): expected once, recorded 0
- flow ('mobile', 'мтс'): expected once, recorded 0
- flow ('mobile', 'офис на 13 человек на линуксе'): expected once, recorded 0
- flow ('mobile', 'сканер-вс'): expected once, recorded 0
- licence/desktop: expected once, recorded 0
- licence/mobile: expected once, recorded 0
- site/desktop: expected once, recorded 0
- site/mobile: expected once, recorded 0
- escape/desktop: expected once, recorded 0
- escape/mobile: expected once, recorded 0
- latest_query/desktop: expected once, recorded 0
- latest_query/mobile: expected once, recorded 0
- suggestion_selection/desktop: expected once, recorded 0
- suggestion_selection/mobile: expected once, recorded 0
- cleanup: browser_closed not confirmed
- run error: TargetClosedError: BrowserType.launch: Target page, context or browser has been closed
Browser logs:

<launching> /Users/nagimov-timur/Library/Caches/ms-playwright/chromium_headless_shell-1248/chrome-headless-shell-mac-arm64/chrome-headless-shell --disable-field-trial-config --disable-background-networking --disable-background-timer-throttling --disable-backgrounding-occluded-windows --disable-back-forward-cache --disable-breakpad --disable-component-extensions-with-background-pages --disable-component-update --no-default-browser-check --disable-default-apps --disable-dev-shm-usage --disable-edgeupdater --disable-extensions --disable-features=AvoidUnnecessaryBeforeUnloadCheckSync,DestroyProfileOnBrowserClose,HttpsUpgrades,HttpsFirstBalancedModeAutoEnable,LensOverlay,MediaRouter,PaintHolding,ThirdPartyStoragePartitioning,AvoidCorsURLLoaderRestartOnRedirect,TcpPortRandomizationWin,OptimizationHints,NetworkTimeServiceQuerying,AimEnabled,PreconnectToSearch,msForceBrowserSignIn,msEdgeUpdateLaunchServicesPreferredVersion --enable-features=CDPScreenshotNewSurface,SkipListAccountsWithoutGaiaCookies --allow-pre-commit-input --disable-hang-monitor --disable-ipc-flooding-protection --disable-popup-blocking --disable-prompt-on-repost --disable-renderer-backgrounding --disable-updater-scheduler --force-color-profile=srgb --metrics-recording-only --no-first-run --password-store=basic --use-mock-keychain --no-service-autorun --disable-search-engine-choice-screen --unsafely-disable-devtools-self-xss-warnings --enable-unsafe-swiftshader --edge-skip-compat-layer-relaunch --disable-stack-profiler --disable-infobars --disable-sync --do-not-de-elevate --headless --hide-scrollbars --mute-audio --blink-settings=primaryHoverType=2,availableHoverTypes=2,primaryPointerType=4,availablePointerTypes=4 --no-sandbox --user-data-dir=/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1165-e2-a1/.agflow/run/tmp/playwright_chromiumdev_profile-OwDsiL --remote-debugging-pipe --no-startup-window
<launched> pid=80949
[pid=80949][err] [1126/175239.117655:ERROR:base/power_monitor/thermal_state_observer_mac.mm:122] ThermalStateObserverMac unable to register to power notifications. Result: 9
[pid=80949][err] [1126/175239.136354:ERROR:net/dns/dns_config_service_posix.cc:139] DNS config watch failed to start.
[pid=80949][err] [1126/175239.145907:FATAL:base/apple/mach_port_rendezvous_mac.cc:159] Check failed: kr == KERN_SUCCESS. bootstrap_check_in org.chromium.Chromium.MachPortRendezvousServer.80949: Permission denied (1100)
Call log:
  - <launching> /Users/nagimov-timur/Library/Caches/ms-playwright/chromium_headless_shell-1248/chrome-headless-shell-mac-arm64/chrome-headless-shell --disable-field-trial-config --disable-background-networking --disable-background-timer-throttling --disable-backgrounding-occluded-windows --disable-back-forward-cache --disable-breakpad --disable-component-extensions-with-background-pages --disable-component-update --no-default-browser-check --disable-default-apps --disable-dev-shm-usage --disable-edgeupdater --disable-extensions --disable-features=AvoidUnnecessaryBeforeUnloadCheckSync,DestroyProfileOnBrowserClose,HttpsUpgrades,HttpsFirstBalancedModeAutoEnable,LensOverlay,MediaRouter,PaintHolding,ThirdPartyStoragePartitioning,AvoidCorsURLLoaderRestartOnRedirect,TcpPortRandomizationWin,OptimizationHints,NetworkTimeServiceQuerying,AimEnabled,PreconnectToSearch,msForceBrowserSignIn,msEdgeUpdateLaunchServicesPreferredVersion --enable-features=CDPScreenshotNewSurface,SkipListAccountsWithoutGaiaCookies --allow-pre-commit-input --disable-hang-monitor --disable-ipc-flooding-protection --disable-popup-blocking --disable-prompt-on-repost --disable-renderer-backgrounding --disable-updater-scheduler --force-color-profile=srgb --metrics-recording-only --no-first-run --password-store=basic --use-mock-keychain --no-service-autorun --disable-search-engine-choice-screen --unsafely-disable-devtools-self-xss-warnings --enable-unsafe-swiftshader --edge-skip-compat-layer-relaunch --disable-stack-profiler --disable-infobars --disable-sync --do-not-de-elevate --headless --hide-scrollbars --mute-audio --blink-settings=primaryHoverType=2,availableHoverTypes=2,primaryPointerType=4,availablePointerTypes=4 --no-sandbox --user-data-dir=/Users/nagimov-timur/.agflow/work/hackathon-softline-smart-49043f6c86/T-1165-e2-a1/.agflow/run/tmp/playwright_chromiumdev_profile-OwDsiL --remote-debugging-pipe --no-startup-window
  - <launched> pid=80949
  - [pid=80949][err] [1126/175239.117655:ERROR:base/power_monitor/thermal_state_observer_mac.mm:122] ThermalStateObserverMac unable to register to power notifications. Result: 9
  - [pid=80949][err] [1126/175239.136354:ERROR:net/dns/dns_config_service_posix.cc:139] DNS config watch failed to start.
  - [pid=80949][err] [1126/175239.145907:FATAL:base/apple/mach_port_rendezvous_mac.cc:159] Check failed: kr == KERN_SUCCESS. bootstrap_check_in org.chromium.Chromium.MachPortRendezvousServer.80949: Permission denied (1100)
  - [pid=80949] <gracefully close start>
  - [pid=80949] <kill>
  - [pid=80949] <will force kill>
  - [pid=80949] exception while trying to kill process: Error: kill EPERM
  - [pid=80949] <process did exit: exitCode=null, signal=SIGTRAP>
  - [pid=80949] starting temporary directories cleanup
  - [pid=80949] finished temporary directories cleanup
  - [pid=80949] <gracefully close end>


External requests aborted: 0. External images were not loaded; missing-image placeholders are expected.

JavaScript page errors: 0.

Raw DOM observations, response hashes, source hashes, catalogue hashes, licence transitions and cleanup observations: [evidence.json](evidence.json).
