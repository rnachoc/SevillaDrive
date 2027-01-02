#pragma once

#include "Traffic/TrafficNetwork.h"

/** Lee la red de tráfico que genera Tools/geo (traffic.json). Devuelve false y explica en OutError lo que falle. */
bool ReadTrafficNetwork(const FString& Json, FTrafficNetwork& OutNetwork, FString& OutError);
