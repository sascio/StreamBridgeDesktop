plugins {
    java
    alias(libs.plugins.sentry.jvm.gradle)
}

// Crash-reporting source upload is optional. Without StreamBridge's own Sentry
// credentials the upload cannot run, and it must not fail the build: the
// installers themselves do not depend on it.
val sentryAuthToken = providers.environmentVariable("SENTRY_AUTH_TOKEN")
    .orNull
    ?.trim()
    ?.takeIf { it.isNotBlank() }
val sentryOrg = providers.environmentVariable("SENTRY_ORG")
    .orNull
    ?.trim()
    ?.takeIf { it.isNotBlank() }
val sentryProject = providers.environmentVariable("SENTRY_PROJECT")
    .orNull
    ?.trim()
    ?.takeIf { it.isNotBlank() }
val canUploadToSentry = sentryAuthToken != null && sentryOrg != null && sentryProject != null

sentry {
    includeSourceContext.set(canUploadToSentry)
    autoUploadSourceContext.set(canUploadToSentry)
    additionalSourceDirsForSourceContext.set(
        setOf(
            "../composeApp/src/commonMain/kotlin",
            "../composeApp/src/desktopMain/kotlin",
            "../composeApp/src/fullCommonMain/kotlin",
        ),
    )
    includeDependenciesReport.set(false)
    telemetry.set(false)
    org.set(sentryOrg ?: "")
    projectName.set(sentryProject ?: "")
    sentryAuthToken?.let(authToken::set)
    autoInstallation {
        enabled.set(false)
    }
}

// The upload task is invoked explicitly by the release workflow. Skip it rather
// than fail when no Sentry destination is configured.
tasks.matching { it.name.startsWith("sentryUploadSourceBundle") }.configureEach {
    enabled = canUploadToSentry
}
