#pragma once

#include <stdbool.h>

typedef void (*StreamBridgeAppIconCompletion)(bool);

bool StreamBridgeSupportsAlternateAppIcons(void);
bool StreamBridgeIsCurrentAlternateAppIcon(const char *name);
void StreamBridgeSetAlternateAppIconName(const char *name, StreamBridgeAppIconCompletion completion);
