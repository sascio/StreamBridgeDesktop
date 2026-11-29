package com.nuvio.app.features.profiles

import com.nuvio.app.core.ui.StreamBridgeToastController
import nuvio.composeapp.generated.resources.Res
import nuvio.composeapp.generated.resources.profile_already_active
import org.jetbrains.compose.resources.getString

internal fun routeProfileSelection(
    profile: StreamBridgeProfile,
    isEditMode: Boolean,
    activeProfileIndex: Int? = null,
    onEditProfile: (StreamBridgeProfile) -> Unit,
    onActiveProfileSelected: (StreamBridgeProfile) -> Unit,
    onPinRequired: (StreamBridgeProfile) -> Unit,
    onProfileSelected: (StreamBridgeProfile) -> Unit,
) {
    when {
        isEditMode -> onEditProfile(profile)
        profile.profileIndex == activeProfileIndex -> onActiveProfileSelected(profile)
        profile.pinEnabled -> onPinRequired(profile)
        else -> onProfileSelected(profile)
    }
}

internal suspend fun showAlreadyActiveProfileToast(profile: StreamBridgeProfile) {
    StreamBridgeToastController.show(getString(Res.string.profile_already_active, profile.name))
}
