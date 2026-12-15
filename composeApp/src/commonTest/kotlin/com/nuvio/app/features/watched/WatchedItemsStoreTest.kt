package com.nuvio.app.features.watched

import com.nuvio.app.features.tracking.TrackingProviderId
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.coroutineScope
import kotlinx.coroutines.launch
import kotlinx.coroutines.runBlocking
import kotlin.test.Test
import kotlin.test.assertEquals

class WatchedItemsStoreTest {
    @Test
    fun `concurrent updates publish coherent item snapshots`() = runBlocking {
        val store = WatchedItemsStore()

        coroutineScope {
            repeat(4) { writer ->
                launch(Dispatchers.Default) {
                    repeat(500) { index ->
                        val key = "$writer:$index"
                        val item = WatchedItem(
                            id = key,
                            type = "movie",
                            name = key,
                            markedAtEpochMs = index.toLong(),
                        )
                        store.update { nuvioItems, providerItems, dirtyStreamBridgeKeys, dirtyProviderKeys ->
                            nuvioItems[key] = item
                            providerItems
                                .getOrPut(TrackingProviderId.TRAKT, ::mutableMapOf)[key] = item
                            dirtyStreamBridgeKeys += key
                            dirtyProviderKeys
                                .getOrPut(TrackingProviderId.TRAKT, ::mutableSetOf) += key
                        }
                    }
                }
            }
            repeat(4) {
                launch(Dispatchers.Default) {
                    repeat(500) {
                        store.read { nuvioItems, providerItems, dirtyStreamBridgeKeys, dirtyProviderKeys ->
                            val nuvioKeys = nuvioItems.keys.toSet()
                            assertEquals(nuvioKeys, providerItems[TrackingProviderId.TRAKT].orEmpty().keys)
                            assertEquals(nuvioKeys, dirtyStreamBridgeKeys)
                            assertEquals(nuvioKeys, dirtyProviderKeys[TrackingProviderId.TRAKT].orEmpty())
                        }
                    }
                }
            }
        }

        store.read { nuvioItems, providerItems, dirtyStreamBridgeKeys, dirtyProviderKeys ->
            assertEquals(2_000, nuvioItems.size)
            assertEquals(nuvioItems.keys, providerItems[TrackingProviderId.TRAKT].orEmpty().keys)
            assertEquals(nuvioItems.keys, dirtyStreamBridgeKeys)
            assertEquals(nuvioItems.keys, dirtyProviderKeys[TrackingProviderId.TRAKT])
        }
    }
}
