#!/usr/bin/env python3
"""Generate Simple Top-N Filter design doc using google_html.py template."""

import sys
sys.path.insert(0, "/Users/suhas/work/code/mlspp")

from google_html import GoogleDoc, SVG


def build_doc():
    doc = GoogleDoc("Simple Top-N Filter", subtitle="moqx Relay Track Selection")

    # ── Navigation ────────────────────────────────────────────────────────
    doc.nav_section("Overview")
    doc.nav_link("Introduction", "#intro", "auto_awesome")
    doc.nav_link("Problem Space", "#problem", "help_outline")
    doc.nav_link("Architecture", "#architecture", "account_tree")
    doc.nav_section("Core Design")
    doc.nav_link("SimpleTopNTracker", "#tracker", "hub")
    doc.nav_link("N+X Snapshot", "#snapshot", "filter_list")
    doc.nav_link("Lock-Free Reads", "#lockfree", "bolt")
    doc.nav_link("Coalesced Flush", "#flush", "compress")
    doc.nav_section("Selection")
    doc.nav_link("SimpleTopNRanking", "#ranking", "leaderboard")
    doc.nav_link("Self-Exclusion", "#self-exclusion", "person_off")
    doc.nav_link("Delta Updates", "#delta", "swap_horiz")
    doc.nav_section("Integration")
    doc.nav_link("Ingest Path", "#ingest", "input")
    doc.nav_link("Egress Path", "#egress", "output")
    doc.nav_link("Relay Wiring", "#wiring", "cable")
    doc.nav_section("Reference")
    doc.nav_link("Data Structures", "#data-structures", "data_object")
    doc.nav_link("Performance", "#performance", "speed")
    doc.nav_link("Test Coverage", "#tests", "science")
    doc.nav_section("Comparison")
    doc.nav_link("Simple vs Complex", "#comparison", "compare_arrows")

    # ── Hero ──────────────────────────────────────────────────────────────
    doc.hero(
        "Simple Top-N Filter Design",
        "Lock-free, snapshot-based track selection for large-scale MoQ conferencing relays.",
        chips=["MoQ Transport", "C++20", "Lock-Free", "N+X Algorithm"],
    )

    # ══════════════════════════════════════════════════════════════════════
    # INTRODUCTION
    # ══════════════════════════════════════════════════════════════════════
    doc.h2("Introduction", id="intro")
    doc.p(
        "The **Simple Top-N Filter** is a relay-level track selection system in moqx "
        "that delivers only the top-N ranked tracks to each subscriber based on a "
        "numeric property value, such as audio level. It is designed for "
        "large-scale conferencing where thousands of subscribers each want only "
        "the loudest N speakers at any moment."
    )
    doc.p(
        "This document covers the `track_filter_v2` branch implementation: the "
        "**Simple (N+X)** ranking mode, which trades some features of the original "
        "`PropertyRanking` for dramatically better throughput and simpler reasoning."
    )

    doc.card(
        "Design Goal",
        "A single global snapshot per namespace, lock-free reads on the egress hot "
        "path, and O(1) amortized selection updates -- enabling 10,000+ concurrent "
        "subscribers with sub-millisecond filter evaluation.",
        color="blue",
    )

    # ══════════════════════════════════════════════════════════════════════
    # PROBLEM SPACE
    # ══════════════════════════════════════════════════════════════════════
    doc.h2("Problem Space", id="problem")
    doc.p(
        "In a MoQ conferencing relay, many publishers continuously send tracks "
        "(e.g., audio streams) with varying property values (e.g., audio level). "
        "Subscribers request the top-N loudest tracks. The relay must:"
    )
    doc.ol([
        "**Rank** all published tracks by a property value (descending).",
        "**Select** the top-N for each subscriber, possibly excluding the subscriber's own tracks.",
        "**React** to rank changes in real time, promoting and evicting tracks.",
        "**Scale** to thousands of subscribers without per-subscriber lock contention.",
    ])

    # Problem illustration
    svg = SVG(840, 300)
    svg.title("Conferencing Scenario: Publishers, Relay, Subscribers")

    # Publishers column
    svg.rect(30, 50, 160, 50, fill="blue", rx=10)
    svg.text(110, 80, "Publisher A", size=13, color="white", weight="bold")
    svg.rect(30, 115, 160, 50, fill="blue", rx=10)
    svg.text(110, 145, "Publisher B", size=13, color="white", weight="bold")
    svg.rect(30, 180, 160, 50, fill="blue", rx=10)
    svg.text(110, 210, "Publisher C", size=13, color="white", weight="bold")
    svg.text(110, 262, "audio_level = 90", size=11, color="grey-light")
    svg.text(110, 278, "audio_level = 30", size=11, color="grey-light")

    # Relay
    svg.rect(290, 80, 230, 150, fill="#e8f0fe", stroke="blue", rx=14)
    svg.label(405, 115, "moqx Relay", size=16, color="#1a73e8")
    svg.rect(310, 130, 190, 35, fill="white", stroke="blue", rx=6, stroke_width=1)
    svg.label(405, 153, "Top-N Filter (N=2)", size=12, color="#1a73e8")
    svg.rect(310, 175, 190, 35, fill="white", stroke="blue", rx=6, stroke_width=1)
    svg.label(405, 198, "Snapshot Engine", size=12, color="#1a73e8")

    # Subscribers column
    svg.rect(620, 50, 180, 40, fill="green", rx=10)
    svg.text(710, 76, "Subscriber 1", size=13, color="white", weight="bold")
    svg.rect(620, 105, 180, 40, fill="green", rx=10)
    svg.text(710, 131, "Subscriber 2", size=13, color="white", weight="bold")
    svg.rect(620, 160, 180, 40, fill="green", rx=10)
    svg.text(710, 186, "... (10,000+)", size=13, color="white", weight="bold")
    svg.rect(620, 215, 180, 40, fill="#34a853", rx=10, opacity=0.6)
    svg.text(710, 241, "Pub-Subscriber", size=13, color="white", weight="bold")

    # Arrows
    svg.arrow(190, 80, 285, 120, color="blue")
    svg.arrow(190, 140, 285, 150, color="blue")
    svg.arrow(190, 205, 285, 190, color="blue")
    svg.arrow(520, 130, 615, 70, color="green")
    svg.arrow(520, 150, 615, 125, color="green")
    svg.arrow(520, 165, 615, 180, color="green")
    svg.arrow(520, 185, 615, 235, color="green")

    svg.text(240, 98, "ingest", size=10, color="grey-light")
    svg.text(570, 98, "egress", size=10, color="grey-light")

    doc.diagram(svg.render(),
                "Figure 1: Publishers send tracks to the relay; the Top-N filter "
                "selects the best N tracks per subscriber on the egress path.")

    # ══════════════════════════════════════════════════════════════════════
    # ARCHITECTURE
    # ══════════════════════════════════════════════════════════════════════
    doc.h2("Architecture", id="architecture")
    doc.p("The system is organized into three layers:")

    doc.table(
        headers=["Layer", "Component", "Responsibility"],
        rows=[
            ["Ingest", "TopNFilter", "Extract property values from object extensions"],
            ["Ranking", "SimpleTopNTracker", "Maintain global sorted snapshot of all tracks"],
            ["Selection", "SimpleTopNRanking", "Per-session selection with self-exclusion and deltas"],
        ],
    )

    # Architecture diagram
    svg2 = SVG(840, 420)
    svg2.title("Three-Layer Architecture")

    # Layer 1: Ingest
    svg2.rect(40, 50, 760, 80, fill="#e8f0fe", stroke="blue", rx=12, stroke_width=1.5, dash="6 3")
    svg2.label(80, 72, "INGEST LAYER", size=11, color="#1a73e8")
    svg2.rect(60, 80, 180, 40, fill="blue", rx=8)
    svg2.text(150, 105, "TopNFilter", size=13, color="white", weight="bold")
    svg2.rect(280, 80, 220, 40, fill="blue", rx=8)
    svg2.text(390, 105, "TopNSubgroupConsumer", size=12, color="white", weight="bold")
    svg2.rect(540, 80, 240, 40, fill="#4285f4", rx=8)
    svg2.text(660, 105, "checkProperties(exts)", size=12, color="white", weight="bold")

    svg2.arrow(240, 100, 275, 100, color="blue")
    svg2.arrow(500, 100, 535, 100, color="blue")

    # Layer 2: Ranking
    svg2.rect(40, 155, 760, 100, fill="#e6f4ea", stroke="green", rx=12, stroke_width=1.5, dash="6 3")
    svg2.label(80, 177, "RANKING LAYER", size=11, color="#137333")
    svg2.rect(60, 190, 200, 50, fill="green", rx=8)
    svg2.text(160, 210, "SimpleTopNTracker", size=13, color="white", weight="bold")
    svg2.text(160, 228, "(global per namespace)", size=10, color="white")

    svg2.rect(300, 190, 170, 50, fill="green", rx=8)
    svg2.text(385, 210, "TrackIndex", size=13, color="white", weight="bold")
    svg2.text(385, 228, "F14FastMap", size=10, color="white")

    svg2.rect(510, 190, 140, 50, fill="green", rx=8)
    svg2.text(580, 210, "Snapshot", size=13, color="white", weight="bold")
    svg2.text(580, 228, "sorted vector", size=10, color="white")

    svg2.rect(690, 190, 90, 50, fill="#34a853", rx=8, opacity=0.7)
    svg2.text(735, 210, "atomic", size=12, color="white", weight="bold")
    svg2.text(735, 228, "ptr", size=10, color="white")

    svg2.arrow(260, 215, 295, 215, color="green")
    svg2.arrow(470, 215, 505, 215, color="green")
    svg2.arrow(650, 215, 685, 215, color="green")

    # Layer 3: Selection
    svg2.rect(40, 280, 760, 110, fill="#fef7e0", stroke="yellow", rx=12, stroke_width=1.5, dash="6 3")
    svg2.label(80, 302, "SELECTION LAYER", size=11, color="#b06000")

    svg2.rect(60, 310, 200, 50, fill="#f29900", rx=8)
    svg2.text(160, 330, "SimpleTopNRanking", size=13, color="white", weight="bold")
    svg2.text(160, 348, "(per-session adapter)", size=10, color="white")

    svg2.rect(300, 310, 160, 50, fill="#f29900", rx=8)
    svg2.text(380, 330, "Pure Subscriber", size=12, color="white", weight="bold")
    svg2.text(380, 348, "Groups (by N)", size=10, color="white")

    svg2.rect(500, 310, 160, 50, fill="#f29900", rx=8)
    svg2.text(580, 330, "Pub-Subscriber", size=12, color="white", weight="bold")
    svg2.text(580, 348, "Self-Exclusion", size=10, color="white")

    svg2.rect(700, 310, 80, 50, fill="#f29900", rx=8, opacity=0.7)
    svg2.text(740, 330, "Delta", size=12, color="white", weight="bold")
    svg2.text(740, 348, "Updates", size=10, color="white")

    svg2.arrow(260, 335, 295, 335, color="#b06000")
    svg2.arrow(460, 335, 495, 335, color="#b06000")
    svg2.arrow(660, 335, 695, 335, color="#b06000")

    # Cross-layer arrows
    svg2.arrow(150, 120, 150, 185, color="grey")
    svg2.text(175, 155, "onValueChanged", size=10, color="grey-light")

    svg2.arrow(580, 240, 580, 305, color="grey")
    svg2.text(620, 275, "onSnapshotChanged", size=10, color="grey-light")

    doc.diagram(svg2.render(),
                "Figure 2: Ingest extracts property values; Ranking maintains a "
                "global sorted snapshot; Selection adapts per-session with self-exclusion.")

    # ══════════════════════════════════════════════════════════════════════
    # SIMPLE TOP-N TRACKER
    # ══════════════════════════════════════════════════════════════════════
    doc.h2("SimpleTopNTracker", id="tracker")
    doc.p(
        "The `SimpleTopNTracker` is the core ranking engine. It maintains a "
        "**single global data structure per namespace** that tracks all published "
        "tracks, sorted by property value descending. It is designed for two "
        "distinct access patterns:"
    )
    doc.ul([
        "**Write path (cold)**: Mutex-protected updates when tracks register, "
        "change value, or are removed.",
        "**Read path (hot)**: Lock-free snapshot access via `std::atomic<shared_ptr<Snapshot>>`.",
    ])

    doc.card(
        "Key Insight",
        "Writes are infrequent (one per property update from each publisher), "
        "but reads happen on every egress evaluation for every subscriber. "
        "By separating the paths, the hot read path never blocks.",
        color="green",
    )

    doc.h3("Core State")
    doc.code("""
        // Global track index (write-path, mutex-protected)
        F14FastMap<FullTrackName, TrackInfo>  trackIndex_;

        // Immutable sorted snapshot (read-path, lock-free)
        std::atomic<std::shared_ptr<Snapshot>>  snapshot_;

        // Session bookkeeping
        F14FastMap<MoQSession*, size_t>  publisherTrackCount_;
        std::atomic<uint8_t>  maxN_;
        std::atomic<uint8_t>  maxTracksPerPublisher_;
        std::atomic<uint64_t> snapshotVersion_;
        std::atomic<bool>     dirty_;
    """, lang="cpp")

    doc.h3("Lifecycle Methods")
    doc.table(
        headers=["Method", "Path", "Description"],
        rows=[
            ["`registerTrack(ftn, value, publisher)`", "Write", "Add track to index, rebuild snapshot, fire callback"],
            ["`updateSortValue(ftn, value)`", "Write", "Update value, set dirty flag (deferred rebuild)"],
            ["`removeTrack(ftn)`", "Write", "Remove track, rebuild, fire callback with removed track"],
            ["`flush()`", "Write", "If dirty, rebuild snapshot (respects flushInterval)"],
            ["`loadSnapshot()`", "Read", "Atomic load of current snapshot (lock-free)"],
            ["`shouldForward(ftn, N, snapshot)`", "Read", "Check if track is in top-N (no self-exclusion)"],
            ["`sweepIdle()`", "Write", "Remove tracks idle beyond timeout from top-N window"],
        ],
    )

    # ══════════════════════════════════════════════════════════════════════
    # N+X SNAPSHOT
    # ══════════════════════════════════════════════════════════════════════
    doc.h2("The N+X Snapshot Algorithm", id="snapshot")
    doc.p(
        "The snapshot is a sorted `std::vector<TrackRank>` containing the top "
        "tracks. Its size is carefully computed to handle self-exclusion:"
    )
    doc.code("""
        snapshot_size = min(total_tracks, max_N + max_X)

        where:
          N = maximum subscriber top-N request across all sessions
          X = maximum tracks published by any single publisher
    """)
    doc.p(
        "**Why N+X?** A publisher-subscriber who publishes X tracks and wants "
        "top-N non-self tracks needs to scan past their own tracks. In the "
        "worst case, all X of their tracks are in the top positions. The "
        "snapshot must be large enough so they can still find N non-self entries."
    )

    # N+X illustration
    svg3 = SVG(840, 300)
    svg3.title("N+X Snapshot Sizing (N=3, X=2)")

    # Snapshot slots
    y_base = 70
    slot_w = 120
    slot_h = 38
    gap = 6
    x_start = 65

    labels = [
        ("Track D", "val=95", "green"),       # rank 0
        ("Track A*", "val=90", "red"),         # rank 1 (self)
        ("Track E", "val=85", "green"),        # rank 2
        ("Track B*", "val=80", "red"),         # rank 3 (self)
        ("Track F", "val=75", "green"),        # rank 4
    ]

    for i, (name, val, color) in enumerate(labels):
        x = x_start + i * (slot_w + gap)
        svg3.rect(x, y_base, slot_w, slot_h, fill=color, rx=6)
        svg3.text(x + slot_w // 2, y_base + 16, name, size=12, color="white", weight="bold")
        svg3.text(x + slot_w // 2, y_base + 32, val, size=10, color="white")
        svg3.text(x + slot_w // 2, y_base + slot_h + 16, f"rank {i}", size=10, color="grey-light")

    # N boundary
    n_x = x_start + 3 * (slot_w + gap) - gap // 2
    svg3.line(n_x, y_base - 10, n_x, y_base + slot_h + 30, color="blue", width=2, dash="6 3")
    svg3.text(n_x, y_base - 16, "N = 3", size=12, color="blue", weight="bold")

    # N+X boundary
    nx_x = x_start + 5 * (slot_w + gap) - gap // 2
    svg3.line(nx_x, y_base - 10, nx_x, y_base + slot_h + 30, color="red", width=2, dash="6 3")
    svg3.text(nx_x, y_base - 16, "N+X = 5", size=12, color="red", weight="bold")

    # Legend
    svg3.rect(200, 160, 18, 18, fill="green", rx=3)
    svg3.text(230, 174, "Other's track", size=12, color="grey", anchor="start")
    svg3.rect(380, 160, 18, 18, fill="red", rx=3)
    svg3.text(410, 174, "Self-published (Track A*, B*)", size=12, color="grey", anchor="start")

    # Explanation
    svg3.rect(60, 200, 720, 75, fill="#e8f0fe", rx=8)
    svg3.text(420, 222, "Pure subscriber (no self-exclusion): selects ranks 0, 1, 2  ->  D, A, E", size=12, color="#174ea6")
    svg3.text(420, 244, "Pub-subscriber publishing A*, B*: skips self, selects D, E, F  ->  needs rank 4", size=12, color="#174ea6")
    svg3.text(420, 264, "Without N+X sizing, rank 4 (Track F) would be outside the snapshot!", size=12, color="#c5221f")

    doc.diagram(svg3.render(),
                "Figure 3: N+X snapshot sizing ensures pub-subscribers can find enough "
                "non-self tracks even when their own tracks dominate the top positions.")

    doc.h3("Snapshot Rebuild")
    doc.p("When a rebuild is triggered (via `flush()` or `registerTrack()`), the tracker:")
    doc.ol([
        "Collects all entries from `trackIndex_` into a vector.",
        "Sorts by `(propertyValue DESC, arrivalSeq ASC)` -- higher values first, earlier arrivals win ties.",
        "Truncates to `min(total, maxN + maxTracksPerPublisher)` entries.",
        "Atomically stores the new snapshot via `std::atomic_store`.",
        "Increments `snapshotVersion_`.",
        "Fires `onSnapshotChanged(oldSnapshot, newSnapshot)` callback.",
    ])

    doc.code("""
        struct TrackRank {
            FullTrackName ftn;
            uint64_t propertyValue;      // sort key (descending)
            uint64_t arrivalSeq;         // tie-breaker (ascending)
            steady_clock::time_point lastUpdateTs;
            MoQSession* publisherRaw;    // for self-exclusion

            bool operator>(const TrackRank& o) const {
                if (propertyValue != o.propertyValue)
                    return propertyValue > o.propertyValue;
                return arrivalSeq < o.arrivalSeq;
            }
        };
    """, lang="cpp")

    # ══════════════════════════════════════════════════════════════════════
    # LOCK-FREE READS
    # ══════════════════════════════════════════════════════════════════════
    doc.h2("Lock-Free Reads", id="lockfree")
    doc.p(
        "The critical design choice: egress threads (potentially thousands) "
        "read the snapshot without any lock. This is achieved via "
        "`std::atomic<std::shared_ptr<Snapshot>>`."
    )

    # Lock-free diagram
    svg4 = SVG(840, 260)
    svg4.title("Write Path vs Read Path Concurrency")

    # Write path
    svg4.rect(30, 55, 350, 170, fill="#fce8e6", rx=12, stroke="red", stroke_width=1, dash="4 3")
    svg4.label(205, 78, "WRITE PATH (mutex-protected)", size=12, color="#c5221f")

    svg4.rect(50, 90, 140, 35, fill="red", rx=6)
    svg4.text(120, 113, "updateSortValue", size=11, color="white", weight="bold")
    svg4.arrow(190, 107, 220, 107, color="red")
    svg4.rect(225, 90, 80, 35, fill="red", rx=6)
    svg4.text(265, 113, "dirty=1", size=11, color="white", weight="bold")

    svg4.rect(50, 140, 100, 35, fill="red", rx=6)
    svg4.text(100, 163, "flush()", size=11, color="white", weight="bold")
    svg4.arrow(150, 157, 180, 157, color="red")
    svg4.rect(185, 140, 120, 35, fill="red", rx=6)
    svg4.text(245, 163, "rebuildSnap", size=11, color="white", weight="bold")
    svg4.arrow(305, 157, 340, 157, color="red")

    # Atomic boundary
    svg4.rect(355, 100, 80, 80, fill="white", stroke="blue", rx=10, stroke_width=2.5)
    svg4.text(395, 135, "atomic", size=12, color="blue", weight="bold")
    svg4.text(395, 152, "store", size=11, color="blue")

    # Read path
    svg4.rect(460, 55, 350, 170, fill="#e6f4ea", rx=12, stroke="green", stroke_width=1, dash="4 3")
    svg4.label(635, 78, "READ PATH (lock-free)", size=12, color="#137333")

    svg4.rect(480, 95, 80, 35, fill="green", rx=6)
    svg4.text(520, 118, "atomic", size=11, color="white", weight="bold")
    svg4.text(520, 133, "", size=1, color="white")
    svg4.rect(480, 95, 80, 35, fill="green", rx=6)
    svg4.text(520, 118, "load", size=11, color="white", weight="bold")

    svg4.arrow(560, 112, 590, 112, color="green")
    svg4.rect(595, 95, 100, 35, fill="green", rx=6)
    svg4.text(645, 118, "evaluate", size=11, color="white", weight="bold")

    # Multiple reader arrows
    svg4.rect(595, 145, 100, 30, fill="green", rx=6, opacity=0.7)
    svg4.text(645, 165, "subscriber 1", size=9, color="white")
    svg4.rect(595, 180, 100, 30, fill="green", rx=6, opacity=0.5)
    svg4.text(645, 200, "subscriber N", size=9, color="white")
    svg4.text(725, 165, "no", size=10, color="#137333", anchor="start")
    svg4.text(725, 180, "contention", size=10, color="#137333", anchor="start")

    doc.diagram(svg4.render(),
                "Figure 4: Write path is serialized behind a mutex; read path uses "
                "atomic shared_ptr load -- zero contention between egress threads.")

    doc.code("""
        // Write path (cold, mutex-protected)
        void SimpleTopNTracker::rebuildSnapshot() {
            // ... sort trackIndex_, build new vector ...
            std::atomic_store(&snapshot_, newSnapshot);
            snapshotVersion_++;
        }

        // Read path (hot, lock-free)
        std::shared_ptr<Snapshot> SimpleTopNTracker::loadSnapshot() {
            return std::atomic_load(&snapshot_);
        }
    """, lang="cpp")

    # ══════════════════════════════════════════════════════════════════════
    # COALESCED FLUSH
    # ══════════════════════════════════════════════════════════════════════
    doc.h2("Coalesced Flush Strategy", id="flush")
    doc.p(
        "`updateSortValue()` does **not** rebuild the snapshot immediately. "
        "Instead, it sets a `dirty_` flag. The actual rebuild is deferred until "
        "`flush()` is called, which respects a configurable `flushInterval`."
    )

    doc.card(
        "Why coalesce?",
        "In a conference with 50 publishers each sending audio level updates at "
        "50 Hz, the relay receives 2,500 value updates per second. Rebuilding "
        "the snapshot on every update would be wasteful -- most rank changes are "
        "within the same top-N set. Coalescing batches these into periodic "
        "rebuilds.",
        color="yellow",
    )

    # Flush timeline
    svg5 = SVG(840, 200)
    svg5.title("Coalesced Flush Timeline")

    y = 90
    svg5.line(60, y, 780, y, color="grey-border", width=2)

    # Time markers
    events = [
        (100, "update\nval=80", "red", True),
        (180, "update\nval=85", "red", True),
        (240, "update\nval=90", "red", True),
        (320, "flush()", "green", False),
        (420, "update\nval=70", "red", True),
        (500, "update\nval=95", "red", True),
        (560, "update\nval=60", "red", True),
        (640, "flush()", "green", False),
    ]
    for x, label, color, is_update in events:
        svg5.circle(x, y, 5, fill=color)
        lines = label.split("\n")
        for i, ln in enumerate(lines):
            svg5.text(x, y - 18 + i * 14 if is_update else y + 24 + i * 14, ln, size=10, color=color)

    # Dirty flag
    svg5.rect(95, y + 6, 225, 14, fill="red", rx=3, opacity=0.15)
    svg5.text(207, y + 17, "dirty = true", size=9, color="red")
    svg5.rect(415, y + 6, 225, 14, fill="red", rx=3, opacity=0.15)
    svg5.text(527, y + 17, "dirty = true", size=9, color="red")

    # Rebuild markers
    svg5.text(320, y + 50, "rebuild snapshot", size=10, color="green", weight="bold")
    svg5.text(320, y + 64, "(coalesces 3 updates)", size=9, color="grey-light")
    svg5.text(640, y + 50, "rebuild snapshot", size=10, color="green", weight="bold")
    svg5.text(640, y + 64, "(coalesces 3 updates)", size=9, color="grey-light")

    svg5.text(420, y - 60, "flushInterval", size=11, color="blue", weight="bold")
    svg5.line(320, y - 48, 640, y - 48, color="blue", width=1.5, dash="4 3")
    svg5.arrow(320, y - 48, 320, y - 38, color="blue")
    svg5.arrow(640, y - 48, 640, y - 38, color="blue")

    doc.diagram(svg5.render(),
                "Figure 5: Multiple value updates between flushes are coalesced into "
                "a single snapshot rebuild, reducing CPU work.")

    # ══════════════════════════════════════════════════════════════════════
    # SIMPLE TOP-N RANKING (per-session)
    # ══════════════════════════════════════════════════════════════════════
    doc.h2("SimpleTopNRanking", id="ranking")
    doc.p(
        "`SimpleTopNRanking` wraps `SimpleTopNTracker` and adds per-session "
        "selection state. It is the component that decides which tracks each "
        "individual subscriber receives."
    )

    doc.h3("Two Session Types")
    doc.table(
        headers=["Type", "Self-Exclusion?", "Grouping", "Optimization"],
        rows=[
            ["Pure Subscriber", "No", "Grouped by N value", "Single shared selection set per group"],
            ["Publisher-Subscriber", "Yes (skip own tracks)", "Individual", "Cached self-position for fast rejection"],
        ],
    )

    # Session types diagram
    svg6 = SVG(840, 280)
    svg6.title("Session Classification and Selection Strategies")

    # Pure subscribers group
    svg6.rect(40, 55, 360, 195, fill="#e6f4ea", rx=12, stroke="green", stroke_width=1, dash="4 3")
    svg6.label(220, 78, "PURE SUBSCRIBERS", size=12, color="#137333")

    svg6.rect(60, 95, 130, 35, fill="green", rx=6)
    svg6.text(125, 118, "N=2 Group", size=11, color="white", weight="bold")
    svg6.rect(60, 140, 95, 25, fill="green", rx=4, opacity=0.6)
    svg6.text(107, 157, "Sub A", size=10, color="white")
    svg6.rect(165, 140, 95, 25, fill="green", rx=4, opacity=0.6)
    svg6.text(212, 157, "Sub B", size=10, color="white")
    svg6.rect(60, 170, 95, 25, fill="green", rx=4, opacity=0.4)
    svg6.text(107, 187, "Sub C", size=10, color="white")

    svg6.rect(220, 95, 130, 35, fill="green", rx=6)
    svg6.text(285, 118, "N=5 Group", size=11, color="white", weight="bold")
    svg6.rect(220, 140, 95, 25, fill="green", rx=4, opacity=0.6)
    svg6.text(267, 157, "Sub D", size=10, color="white")

    svg6.rect(60, 210, 300, 30, fill="white", stroke="green", rx=6, stroke_width=1)
    svg6.text(210, 230, "Compute once per group, share selection set", size=11, color="#137333")

    # Publisher-subscribers
    svg6.rect(440, 55, 360, 195, fill="#fef7e0", rx=12, stroke="yellow", stroke_width=1, dash="4 3")
    svg6.label(620, 78, "PUBLISHER-SUBSCRIBERS", size=12, color="#b06000")

    svg6.rect(460, 95, 160, 55, fill="#f29900", rx=6)
    svg6.text(540, 116, "Panelist P1", size=11, color="white", weight="bold")
    svg6.text(540, 134, "publishes 2 tracks", size=9, color="white")

    svg6.rect(640, 95, 140, 55, fill="#f29900", rx=6)
    svg6.text(710, 116, "Panelist P2", size=11, color="white", weight="bold")
    svg6.text(710, 134, "publishes 1 track", size=9, color="white")

    svg6.rect(460, 170, 320, 30, fill="white", stroke="#f29900", rx=6, stroke_width=1)
    svg6.text(620, 190, "Individual reconciliation with self-exclusion", size=11, color="#b06000")

    svg6.rect(460, 210, 320, 30, fill="white", stroke="#f29900", rx=6, stroke_width=1)
    svg6.text(620, 230, "Cached lastSelfPosition for O(1) fast rejection", size=11, color="#b06000")

    doc.diagram(svg6.render(),
                "Figure 6: Pure subscribers share computation; publisher-subscribers "
                "need individual self-exclusion.")

    # ══════════════════════════════════════════════════════════════════════
    # SELF-EXCLUSION
    # ══════════════════════════════════════════════════════════════════════
    doc.h2("Self-Exclusion Algorithm", id="self-exclusion")
    doc.p(
        "Publisher-subscribers must not receive their own tracks in the top-N. "
        "The naive approach -- scanning the entire snapshot for each subscriber "
        "-- would be O(snapshot_size) per evaluation. The Simple design uses a "
        "**cached self-position** for O(1) fast rejection."
    )

    doc.h3("Fast Rejection Predicate")
    doc.code("""
        // O(1) fast rejection: can this track possibly be in top-N non-self?
        static bool mightBeInTopN(
            size_t trackPosition,   // position of track in snapshot
            uint64_t n,             // subscriber's requested top-N
            uint8_t lastSelfPos     // cached position of furthest self-track
        ) {
            return trackPosition < n + lastSelfPos + 1;
        }
    """, lang="cpp")

    doc.p(
        "If `mightBeInTopN()` returns false, the track is **definitely** not "
        "in this subscriber's top-N -- no further scanning needed. Only when it "
        "returns true does the system fall back to a linear scan counting "
        "non-self tracks."
    )

    # Self-exclusion example
    svg7 = SVG(840, 280)
    svg7.title("Self-Exclusion Fast Rejection Example (N=3)")

    y = 80
    slot_w = 95
    gap = 6
    x_start = 50

    # Snapshot entries
    entries = [
        ("Track D", "val=95", "green", True),    # 0
        ("Track A*", "val=90", "red", False),     # 1 (self)
        ("Track E", "val=85", "green", True),     # 2
        ("Track B*", "val=80", "red", False),     # 3 (self) <- lastSelfPos
        ("Track F", "val=75", "green", True),     # 4
        ("Track G", "val=70", "green", True),     # 5
        ("Track H", "val=65", "green", False),    # 6
    ]
    for i, (name, val, color, selected) in enumerate(entries):
        x = x_start + i * (slot_w + gap)
        opacity = 1.0 if selected else (0.6 if color == "red" else 0.3)
        svg7.rect(x, y, slot_w, 38, fill=color, rx=6, opacity=opacity)
        svg7.text(x + slot_w // 2, y + 16, name, size=10, color="white", weight="bold")
        svg7.text(x + slot_w // 2, y + 32, val, size=9, color="white")
        svg7.text(x + slot_w // 2, y + 52, f"pos {i}", size=9, color="grey-light")
        if selected:
            svg7.text(x + slot_w // 2, y - 8, "SELECTED", size=8, color="green", weight="bold")

    # lastSelfPos marker
    self_x = x_start + 3 * (slot_w + gap) + slot_w // 2
    svg7.text(self_x, y + 68, "lastSelfPos = 3", size=10, color="red", weight="bold")

    # Fast rejection zone
    reject_start = x_start + 5 * (slot_w + gap)
    svg7.rect(reject_start - 4, y - 16, (slot_w + gap) * 2 + 4, 56, fill="red",
              rx=6, opacity=0.08, stroke="red", stroke_width=1, dash="4 3")
    svg7.text(reject_start + slot_w, y - 22, "FAST REJECT ZONE", size=9, color="red", weight="bold")
    svg7.text(reject_start + slot_w, y + 72, "pos >= N + lastSelfPos + 1 = 7", size=9, color="red")

    # N+X boundary
    boundary_x = x_start + 5 * (slot_w + gap) - gap // 2
    svg7.line(boundary_x, y - 30, boundary_x, y + 50, color="blue", width=2, dash="4 3")
    svg7.text(boundary_x, y + 84, "N + X = 5", size=10, color="blue", weight="bold")

    # Explanation box
    svg7.rect(50, 170, 740, 85, fill="#e8f0fe", rx=8)
    svg7.text(420, 192, "For subscriber publishing A* and B*, wanting top-3 non-self:", size=12, color="#174ea6")
    svg7.text(420, 212, "Selected: D (pos 0), E (pos 2), F (pos 4) -- skipping self-tracks A*, B*", size=11, color="#174ea6")
    svg7.text(420, 232, "Track G at pos 5: mightBeInTopN(5, 3, 3) = 5 < 7 = true -> scan needed", size=11, color="#b06000")
    svg7.text(420, 248, "Track H at pos 6: mightBeInTopN(6, 3, 3) = 6 < 7 = true, but scan rejects", size=11, color="#c5221f")

    doc.diagram(svg7.render(),
                "Figure 7: Fast rejection eliminates tracks beyond position N + lastSelfPos + 1 "
                "without scanning.")

    # ══════════════════════════════════════════════════════════════════════
    # DELTA UPDATES
    # ══════════════════════════════════════════════════════════════════════
    doc.h2("Delta Updates (In-Place)", id="delta")
    doc.p(
        "When a snapshot changes, the system does **not** rebuild each "
        "subscriber's selection set from scratch. Instead, it computes the "
        "**delta** between old and new selections and applies in-place insertions "
        "and erasures."
    )

    doc.code("""
        // In-place delta computation
        void onSnapshotChanged(oldSnapshot, newSnapshot) {
            for each group (pure subscribers with same N):
                effectiveN = min(N, newSnapshot.size());

                // 1. Find evictions: in old set but not in new top-N
                evictions = [];
                for track in group.selectedTracks:
                    if track not in newSnapshot[0..effectiveN]:
                        evictions.push(track);

                // 2. Find selections: in new top-N but not in old set
                selections = [];
                for i in 0..effectiveN:
                    if newSnapshot[i].ftn not in group.selectedTracks:
                        selections.push(newSnapshot[i].ftn);

                // 3. Apply deltas (O(changes), not O(N))
                for track in evictions:
                    group.selectedTracks.erase(track);
                    fire onEvicted(track, session);
                for track in selections:
                    group.selectedTracks.insert(track);
                    fire onSelected(track, session);
        }
    """)

    doc.h3("Skip Optimizations")
    doc.p(
        "Before computing deltas, two checks can skip the entire computation:"
    )
    doc.table(
        headers=["Check", "Condition", "Reasoning"],
        rows=[
            ["All-selected fast path", "`N >= snapshot.size()` and no membership change",
             "Every track is selected; if no tracks added/removed, nothing changed"],
            ["Boundary unchanged", "`topNBoundaryChanged()` returns false",
             "Compares the first N entries of old vs new snapshot -- if identical, skip"],
        ],
    )

    # ══════════════════════════════════════════════════════════════════════
    # INGEST PATH
    # ══════════════════════════════════════════════════════════════════════
    doc.h2("Ingest Path: Property Extraction", id="ingest")
    doc.p(
        "The `TopNFilter` sits in the publish pipeline as a `TrackConsumerFilter`. "
        "It intercepts every published object, extracts integer extension values "
        "matching registered property types, and fires observer callbacks."
    )

    # Ingest pipeline diagram
    svg8 = SVG(840, 160)
    svg8.title("Ingest Pipeline")

    boxes = [
        (30, "Publisher", "blue"),
        (200, "TopNFilter", "red"),
        (410, "SubgroupConsumer", "#f29900"),
        (630, "Cache/Forwarder", "green"),
    ]
    for x, label, color in boxes:
        svg8.rect(x, 60, 155, 45, fill=color, rx=8)
        svg8.text(x + 77, 88, label, size=12, color="white", weight="bold")

    svg8.arrow(185, 82, 195, 82, color="grey")
    svg8.arrow(355, 82, 405, 82, color="grey")
    svg8.arrow(565, 82, 625, 82, color="grey")

    svg8.text(265, 125, "checkProperties()", size=10, color="red")
    svg8.arrow(265, 105, 265, 115, color="red")
    svg8.text(265, 142, "-> onValueChanged", size=10, color="red")
    svg8.text(265, 155, "-> updateSortValue()", size=10, color="red")

    doc.diagram(svg8.render(),
                "Figure 8: TopNFilter intercepts objects in the publish pipeline "
                "and extracts property values.")

    doc.code("""
        void TopNFilter::checkProperties(const Extensions& extensions) {
            for (auto& [propertyType, entry] : observers_) {
                auto val = extensions.getIntExtension(propertyType);
                if (val.has_value()) {
                    // Update activity timestamp
                    if (activityTarget_) *activityTarget_ = now();

                    // Fire value change callback (if changed)
                    if (entry.lastSeenValue != val) {
                        entry.lastSeenValue = val;
                        entry.observer.onValueChanged(*val);
                    }

                    // Throttled activity notification
                    if (now() - lastActivityNotify_ > activityThreshold_)
                        entry.observer.onActivity();
                }
            }
        }
    """, lang="cpp")

    # ══════════════════════════════════════════════════════════════════════
    # EGRESS PATH
    # ══════════════════════════════════════════════════════════════════════
    doc.h2("Egress Path: Filter Evaluation", id="egress")
    doc.p(
        "On the egress side, when the relay is about to forward an object to a "
        "subscriber, it evaluates whether the track is in the subscriber's "
        "current top-N selection."
    )

    # Egress flow
    svg9 = SVG(840, 200)
    svg9.title("Egress Filter Evaluation Flow")

    svg9.rect(40, 50, 140, 45, fill="blue", rx=8)
    svg9.text(110, 78, "Object arrives", size=11, color="white", weight="bold")

    svg9.arrow(180, 72, 210, 72, color="grey")

    svg9.rect(215, 50, 140, 45, fill="green", rx=8)
    svg9.text(285, 72, "loadSnapshot()", size=11, color="white", weight="bold")
    svg9.text(285, 88, "lock-free", size=9, color="white")

    svg9.arrow(355, 72, 385, 72, color="grey")

    svg9.rect(390, 50, 180, 45, fill="#f29900", rx=8)
    svg9.text(480, 68, "isInTopN?", size=11, color="white", weight="bold")
    svg9.text(480, 86, "(with self-exclusion)", size=9, color="white")

    # Yes/No branches
    svg9.arrow(480, 95, 480, 130, color="grey")

    svg9.rect(390, 135, 85, 35, fill="green", rx=6)
    svg9.text(432, 157, "Forward", size=11, color="white", weight="bold")

    svg9.rect(490, 135, 85, 35, fill="red", rx=6)
    svg9.text(532, 157, "Drop", size=11, color="white", weight="bold")

    svg9.text(440, 128, "yes", size=10, color="green")
    svg9.text(530, 128, "no", size=10, color="red")
    svg9.line(480, 130, 432, 135, color="green")
    svg9.line(480, 130, 532, 135, color="red")

    # Callback path
    svg9.rect(620, 50, 180, 80, fill="#e8f0fe", rx=8, stroke="blue", stroke_width=1)
    svg9.text(710, 72, "onSnapshotChanged", size=10, color="#1a73e8", weight="bold")
    svg9.text(710, 90, "-> SUBSCRIBE_DES", size=10, color="#1a73e8")
    svg9.text(710, 108, "-> UNSUBSCRIBE_DES", size=10, color="#1a73e8")
    svg9.text(710, 126, "(selection delta signals)", size=9, color="grey-light")

    doc.diagram(svg9.render(),
                "Figure 9: Each object is evaluated against the current snapshot; "
                "selection changes trigger subscription delta signals.")

    # ══════════════════════════════════════════════════════════════════════
    # RELAY WIRING
    # ══════════════════════════════════════════════════════════════════════
    doc.h2("Relay Integration Wiring", id="wiring")
    doc.p(
        "The `MoqxRelay` creates rankings per (namespace, property_type) pair "
        "via `getOrCreateRanking()`. It uses the `TopNRankingFactory` to "
        "instantiate either Simple or Complex mode at runtime."
    )

    doc.code("""
        // Factory creates the right implementation
        auto ranking = TopNRankingFactory::create(
            TopNRankingMode::Simple,  // or Complex
            propertyType,
            maxDeselected,
            idleTimeout,
            sweepThrottle,
            getLastActivity,
            onBatchSelected,      // callback: batch-notify pure subscribers
            onSelected,           // callback: track promoted for a session
            onEvicted             // callback: track demoted for a session
        );
    """, lang="cpp")

    doc.p("The relay wires the filter chain at publish time:")
    doc.ol([
        "**Publisher connects** -> relay creates `TopNFilter` in the consumer chain.",
        "`TopNFilter.registerObserver(propertyType, observer)` connects value changes to the tracker.",
        "**Subscriber connects** with `TRACK_FILTER` -> relay calls `addSessionToTopNGroup(N, session)`.",
        "**Value changes** flow: `TopNFilter` -> `updateSortValue()` -> `flush()` -> snapshot rebuild.",
        "**Snapshot changes** fire callbacks -> `SimpleTopNRanking.onSnapshotChanged()` -> delta select/evict.",
        "**Delta signals** -> relay sends `SUBSCRIBE_DES` / `UNSUBSCRIBE_DES` to affected subscribers.",
    ])

    # ══════════════════════════════════════════════════════════════════════
    # DATA STRUCTURES
    # ══════════════════════════════════════════════════════════════════════
    doc.h2("Data Structures Reference", id="data-structures")

    doc.h3("TrackRank")
    doc.p("Element of the immutable sorted snapshot vector:")
    doc.code("""
        struct TrackRank {
            FullTrackName ftn;
            uint64_t propertyValue;
            uint64_t arrivalSeq;
            steady_clock::time_point lastUpdateTs;
            MoQSession* publisherRaw;
        };
        // Sorted: propertyValue DESC, arrivalSeq ASC
    """, lang="cpp")

    doc.h3("SessionSelectionState")
    doc.p("Per-subscriber state maintained by `SimpleTopNRanking`:")
    doc.code("""
        struct SessionSelectionState {
            uint64_t maxSelected;           // N value
            bool forward;                   // whether to forward tracks
            F14FastSet<FullTrackName> selectedTracks;  // currently active
            uint8_t cachedLastSelfPosition; // for fast rejection
            uint64_t cachedSnapshotVersion; // cache invalidation
            bool isPublisher;              // pub-subscriber flag
        };
    """, lang="cpp")

    doc.h3("PropertyObserver")
    doc.p("Callback bundle registered on `TopNFilter`:")
    doc.code("""
        struct PropertyObserver {
            std::function<void(uint64_t)> onValueChanged;  // new property value
            std::function<void()> onTrackEnded;             // PUBLISH_DONE
            std::function<void()> onActivity;               // throttled heartbeat
        };
    """, lang="cpp")

    doc.h3("ITopNRanking Interface")
    doc.p("Abstract interface enabling runtime mode switching:")
    doc.code("""
        class ITopNRanking {
            virtual uint64_t propertyType() = 0;
            virtual void registerTrack(ftn, initialValue, publisher) = 0;
            virtual void updateSortValue(ftn, value) = 0;
            virtual void removeTrack(ftn) = 0;
            virtual void addSessionToTopNGroup(maxSelected, session, forward) = 0;
            virtual void updateSessionForward(maxSelected, session, forward) = 0;
            virtual void removeSessionFromTopNGroup(maxSelected, session) = 0;
            virtual void sweepIdle() = 0;
            virtual void flush() = 0;
            virtual void setFlushInterval(interval) = 0;
        };
    """, lang="cpp")

    # ══════════════════════════════════════════════════════════════════════
    # PERFORMANCE
    # ══════════════════════════════════════════════════════════════════════
    doc.h2("Performance Characteristics", id="performance")

    b = doc.badge
    doc.table(
        headers=["Operation", "Complexity", "Path", "Notes"],
        rows=[
            ["updateSortValue()", b("O(1)", "green"), "Write", "Sets dirty flag only; no rebuild"],
            ["flush() / rebuildSnapshot()", b("O(T log T)", "yellow"), "Write",
             "Sort all tracks; T = total track count"],
            ["loadSnapshot()", b("O(1)", "green"), "Read", "Atomic shared_ptr load"],
            ["shouldForward()", b("O(N+X)", "blue"), "Read", "Linear scan of snapshot"],
            ["isInTopNWithSelfExclusion()", b("O(1) / O(N+X)", "blue"), "Read",
             "O(1) fast rejection; O(N+X) worst case"],
            ["Delta select/evict", b("O(changes)", "green"), "Write",
             "Per-group; amortized O(1)"],
            ["sweepIdle()", b("O(N)", "yellow"), "Write",
             "Scans top-N positions; throttled"],
        ],
        escape=False,
    )

    doc.h3("Scalability")
    doc.ul([
        "**10,000+ subscribers**: Lock-free reads mean no contention on the egress hot path.",
        "**Pure subscriber grouping**: Same-N subscribers share a single selection computation.",
        "**Coalesced flush**: Batches 50+ value updates/sec into periodic rebuilds.",
        "**Memory**: O(N + X) snapshot per namespace -- typically small (e.g., 10-20 entries).",
    ])

    doc.card(
        "Simple vs Complex Trade-off",
        "The Simple (N+X) mode gives up the Complex mode's deselected queue "
        "(for O(1) promotion on removal) and pre-computed waterline keys "
        "(for position-independent self-exclusion). In exchange, it achieves "
        "lock-free reads, simpler reasoning, and better throughput at scale.",
        color="grey",
    )

    # ══════════════════════════════════════════════════════════════════════
    # TESTS
    # ══════════════════════════════════════════════════════════════════════
    doc.h2("Test Coverage", id="tests")

    doc.table(
        headers=["Test Suite", "Focus", "Scale"],
        rows=[
            ["SimpleTopNTrackerBaseTest", "Core tracker logic: register, update, remove, sessions", "~400 cases"],
            ["SimpleTopNTrackerLockFreeTest", "Concurrent snapshot reads during writes", "Stress test"],
            ["SimpleTopNTrackerFastRejectionTest", "O(1) rejection with cached self-position", "Boundary cases"],
            ["TopNFilterTest", "Property observer callbacks, throttling", "~100 cases"],
            ["PropertyRankingBaseTest", "Complex mode: waterline, deselected queue", "Unit tests"],
            ["PropertyRankingSelfExclusionTest", "Complex mode self-exclusion", "Unit tests"],
            ["TopNRankingComparisonTest", "Simple vs Complex behavioral equivalence", "Cross-validation"],
            ["TrackFilterLoadTest", "E2E: 100 panelists + 10K subscribers, top-3", "Load/stress"],
            ["SimpleTopNTrackerPerfTest", "Throughput and latency distributions", "Benchmarks"],
        ],
    )

    doc.p(
        "The load test (`TrackFilterLoadTest`) validates correctness at scale: "
        "100 publisher-subscribers with self-exclusion and 10,000+ pure "
        "subscribers all requesting top-3 tracks, verifying that each session "
        "receives exactly the expected selection."
    )

    # ══════════════════════════════════════════════════════════════════════
    # COMPARISON: SIMPLE vs COMPLEX
    # ══════════════════════════════════════════════════════════════════════
    doc.h2("Simple vs Complex: Design Comparison", id="comparison")
    doc.p(
        "The moqx relay ships two Top-N ranking implementations, selectable at "
        "runtime via `TopNRankingMode`. Both implement the same `ITopNRanking` "
        "interface and produce the same selection results for subscribers, but "
        "differ fundamentally in their internal data structures, concurrency "
        "model, and optimization strategies."
    )

    doc.h3("Architectural Philosophy")

    doc.card(
        "Complex (PropertyRanking): Push-Based, Eager",
        "Maintains a **sorted `std::map`** (red-black tree) as the live ranking. "
        "Every value update immediately repositions the track in the tree. "
        "Selection changes are **eagerly pushed** to sessions via callbacks at "
        "the moment a threshold is crossed. Self-exclusion is handled via "
        "**waterline keys** -- each pub-subscriber stores the RankKey of their "
        "Nth non-self track, and selection is determined by key comparison. "
        "A **deselected queue** provides O(1) promotion when tracks are removed.",
        color="red",
    )

    doc.card(
        "Simple (SimpleTopNTracker): Snapshot-Based, Deferred",
        "Maintains a **flat sorted vector** (snapshot) rebuilt periodically. "
        "Value updates set a dirty flag; actual recomputation is **deferred to "
        "flush()**. The snapshot is shared via `atomic<shared_ptr>` for "
        "**lock-free egress reads**. Self-exclusion uses a **cached position "
        "offset** for O(1) fast rejection. Pure subscribers are **grouped by N** "
        "so selection is computed once per group, not once per session.",
        color="green",
    )

    # Side-by-side architecture diagram
    svg_cmp = SVG(840, 380)
    svg_cmp.title("Structural Comparison")

    # Complex side
    svg_cmp.rect(20, 50, 390, 300, fill="#fce8e6", rx=12, stroke="red", stroke_width=1, dash="6 3")
    svg_cmp.label(215, 72, "COMPLEX (PropertyRanking)", size=13, color="#c5221f")

    svg_cmp.rect(40, 90, 160, 45, fill="red", rx=8)
    svg_cmp.text(120, 108, "std::map", size=12, color="white", weight="bold")
    svg_cmp.text(120, 126, "red-black tree", size=10, color="white")

    svg_cmp.rect(220, 90, 170, 45, fill="red", rx=8, opacity=0.8)
    svg_cmp.text(305, 108, "RankKey ordering", size=11, color="white", weight="bold")
    svg_cmp.text(305, 126, "std::greater<>", size=10, color="white")

    svg_cmp.rect(40, 150, 160, 45, fill="red", rx=8, opacity=0.8)
    svg_cmp.text(120, 168, "TopNGroup", size=12, color="white", weight="bold")
    svg_cmp.text(120, 186, "per N value", size=10, color="white")

    svg_cmp.rect(220, 150, 170, 45, fill="red", rx=8, opacity=0.7)
    svg_cmp.text(305, 168, "Deselected Queue", size=11, color="white", weight="bold")
    svg_cmp.text(305, 186, "std::deque (FIFO)", size=10, color="white")

    svg_cmp.rect(40, 210, 160, 45, fill="red", rx=8, opacity=0.7)
    svg_cmp.text(120, 228, "Waterline Key", size=12, color="white", weight="bold")
    svg_cmp.text(120, 246, "per pub-subscriber", size=10, color="white")

    svg_cmp.rect(220, 210, 170, 45, fill="red", rx=8, opacity=0.6)
    svg_cmp.text(305, 228, "Rank Cache", size=11, color="white", weight="bold")
    svg_cmp.text(305, 246, "lazy rebuild", size=10, color="white")

    svg_cmp.rect(40, 270, 350, 35, fill="white", stroke="red", rx=6, stroke_width=1)
    svg_cmp.text(215, 292, "Mutex on ALL paths (read + write)", size=11, color="#c5221f")

    svg_cmp.rect(40, 315, 350, 25, fill="red", rx=4, opacity=0.15)
    svg_cmp.text(215, 332, "O(log T) insert/erase, O(T) rank cache rebuild", size=10, color="#c5221f")

    # Simple side
    svg_cmp.rect(430, 50, 390, 300, fill="#e6f4ea", rx=12, stroke="green", stroke_width=1, dash="6 3")
    svg_cmp.label(625, 72, "SIMPLE (SimpleTopNTracker)", size=13, color="#137333")

    svg_cmp.rect(450, 90, 160, 45, fill="green", rx=8)
    svg_cmp.text(530, 108, "Snapshot", size=12, color="white", weight="bold")
    svg_cmp.text(530, 126, "sorted vector", size=10, color="white")

    svg_cmp.rect(630, 90, 170, 45, fill="green", rx=8, opacity=0.8)
    svg_cmp.text(715, 108, "atomic<shared_ptr>", size=11, color="white", weight="bold")
    svg_cmp.text(715, 126, "lock-free reads", size=10, color="white")

    svg_cmp.rect(450, 150, 160, 45, fill="green", rx=8, opacity=0.8)
    svg_cmp.text(530, 168, "Subscriber Group", size=11, color="white", weight="bold")
    svg_cmp.text(530, 186, "shared by N", size=10, color="white")

    svg_cmp.rect(630, 150, 170, 45, fill="green", rx=8, opacity=0.7)
    svg_cmp.text(715, 168, "Dirty Flag + Flush", size=11, color="white", weight="bold")
    svg_cmp.text(715, 186, "coalesced rebuilds", size=10, color="white")

    svg_cmp.rect(450, 210, 160, 45, fill="green", rx=8, opacity=0.7)
    svg_cmp.text(530, 228, "Self-Position", size=12, color="white", weight="bold")
    svg_cmp.text(530, 246, "cached uint8", size=10, color="white")

    svg_cmp.rect(630, 210, 170, 45, fill="green", rx=8, opacity=0.6)
    svg_cmp.text(715, 228, "Delta Updates", size=11, color="white", weight="bold")
    svg_cmp.text(715, 246, "in-place insert/erase", size=10, color="white")

    svg_cmp.rect(450, 270, 350, 35, fill="white", stroke="green", rx=6, stroke_width=1)
    svg_cmp.text(625, 292, "Mutex on WRITE only; reads are lock-free", size=11, color="#137333")

    svg_cmp.rect(450, 315, 350, 25, fill="green", rx=4, opacity=0.15)
    svg_cmp.text(625, 332, "O(T log T) rebuild, but amortized via coalescing", size=10, color="#137333")

    doc.diagram(svg_cmp.render(),
                "Figure 10: Side-by-side comparison of internal data structures "
                "and concurrency models.")

    doc.h3("Detailed Feature Comparison")

    b = doc.badge
    doc.table(
        headers=["Aspect", "Complex (PropertyRanking)", "Simple (SimpleTopNTracker)"],
        rows=[
            [
                "Primary data structure",
                "`std::map<RankKey, RankedEntry, greater<>>` (red-black tree)",
                "`std::vector<TrackRank>` (sorted flat vector, immutable snapshot)",
            ],
            [
                "Concurrency model",
                b("Mutex on all paths", "red"),
                b("Lock-free reads, mutex writes", "green"),
            ],
            [
                "Update strategy",
                "Immediate: erase old key, insert new key, check thresholds",
                "Deferred: set dirty flag, coalesce, rebuild on flush()",
            ],
            [
                "Rank computation",
                "`std::distance()` with lazy rank cache (O(T) rebuild)",
                "Implicit from vector index (O(1) after sort)",
            ],
            [
                "Threshold detection",
                "O(log G) binary search on sorted threshold vector",
                "Full snapshot diff (but skipped when boundary unchanged)",
            ],
            [
                "Self-exclusion method",
                "Waterline key: `RankKey` of Nth non-self track per session",
                "Cached position: `lastSelfPosition` uint8 + O(1) fast reject",
            ],
            [
                "Deselected queue",
                b("Yes", "green") + " -- `std::deque` FIFO, O(1) promotion",
                b("No", "red") + " -- re-scan snapshot on removal",
            ],
            [
                "Subscriber grouping",
                "Per-TopNGroup (by N), but individual iteration",
                "Pure subscribers share selection set; compute once per group",
            ],
            [
                "Notification model",
                "Eager push: callbacks fire at threshold crossing",
                "Deferred push: callbacks fire at snapshot change (batch)",
            ],
            [
                "Track state tracking",
                "`TrackState::Selected/Deselected` per track per group",
                "`selectedTracks` F14FastSet per session, delta-updated",
            ],
            [
                "Idle sweep",
                "Per TopNGroup: snapshot Selected, demote + promote",
                "Scan snapshot up to maxN, remove stale tracks globally",
            ],
        ],
        escape=False,
    )

    doc.h3("Concurrency: The Key Difference")
    doc.p(
        "The most impactful difference is the concurrency model. The Complex "
        "implementation protects all access with a mutex -- reads and writes "
        "contend on the same lock. In a relay with 10,000 subscribers, every "
        "egress evaluation must acquire the lock, creating a serialization "
        "bottleneck."
    )
    doc.p(
        "The Simple implementation splits the paths: writes take a mutex to "
        "rebuild the snapshot, but once the snapshot is atomically published, "
        "all egress threads read it lock-free via `std::atomic_load`. This "
        "is the fundamental reason the Simple mode scales better."
    )

    # Concurrency comparison diagram
    svg_conc = SVG(840, 250)
    svg_conc.title("Concurrency Under Load: 10K Subscribers")

    # Complex side
    svg_conc.rect(20, 50, 380, 170, fill="#fce8e6", rx=12, stroke="red", stroke_width=1, dash="4 3")
    svg_conc.label(210, 72, "COMPLEX: Single Mutex", size=12, color="#c5221f")

    # Serialized queue
    for i in range(8):
        x = 40 + i * 44
        opacity = 0.4 + (i * 0.07)
        svg_conc.rect(x, 90, 38, 25, fill="red", rx=4, opacity=opacity)
        svg_conc.text(x + 19, 107, f"S{i+1}", size=8, color="white")

    svg_conc.text(210, 130, "...", size=16, color="red")
    svg_conc.rect(40, 140, 340, 28, fill="white", stroke="red", rx=6, stroke_width=1)
    svg_conc.text(210, 158, "All 10K sessions contend on same mutex", size=10, color="#c5221f")
    svg_conc.rect(40, 178, 340, 28, fill="red", rx=6, opacity=0.15)
    svg_conc.text(210, 196, "Writer blocks ALL readers during update", size=10, color="#c5221f")

    # Simple side
    svg_conc.rect(430, 50, 390, 170, fill="#e6f4ea", rx=12, stroke="green", stroke_width=1, dash="4 3")
    svg_conc.label(625, 72, "SIMPLE: Lock-Free Reads", size=12, color="#137333")

    # Parallel readers
    for i in range(8):
        x = 450 + i * 44
        svg_conc.rect(x, 90, 38, 25, fill="green", rx=4, opacity=0.7)
        svg_conc.text(x + 19, 107, f"S{i+1}", size=8, color="white")

    svg_conc.text(625, 130, "...", size=16, color="green")
    svg_conc.rect(450, 140, 350, 28, fill="white", stroke="green", rx=6, stroke_width=1)
    svg_conc.text(625, 158, "All 10K sessions read snapshot in parallel", size=10, color="#137333")
    svg_conc.rect(450, 178, 350, 28, fill="green", rx=6, opacity=0.15)
    svg_conc.text(625, 196, "Writer rebuilds new snapshot; readers see old until swap", size=10, color="#137333")

    doc.diagram(svg_conc.render(),
                "Figure 11: Under high subscriber counts, the Simple mode's lock-free "
                "reads eliminate the serialization bottleneck.")

    doc.h3("Self-Exclusion: Waterline vs Position Cache")
    doc.p(
        "Both implementations must handle publisher-subscribers who should not "
        "receive their own tracks. They take fundamentally different approaches:"
    )

    doc.card_html(
        "Complex: Waterline Key",
        '<p style="margin-bottom:8px"><strong>How it works:</strong> For each pub-subscriber, '
        'compute the <code>RankKey</code> of the Nth non-self track (the "waterline"). '
        "A track is selected if it's non-self and its key >= the waterline. "
        "The waterline is <strong>key-based</strong>, not position-based.</p>"
        '<p style="margin-bottom:8px"><strong>Pro:</strong> Invariant to self-track rank changes -- '
        "if only the publisher's own tracks move, the waterline doesn't shift.</p>"
        '<p style="margin-bottom:0"><strong>Con:</strong> Requires full <code>rankedTracks_</code> scan '
        "to compute waterline (O(T) per pub-subscriber per reconciliation).</p>",
        color="red",
    )

    doc.card_html(
        "Simple: Cached Self-Position",
        '<p style="margin-bottom:8px"><strong>How it works:</strong> Cache the <strong>position</strong> '
        "of the publisher's furthest self-track in the snapshot as a uint8. At egress, "
        "use <code>mightBeInTopN(pos, N, lastSelfPos)</code> for O(1) fast rejection. "
        "Only scan if the track might be in the selection.</p>"
        '<p style="margin-bottom:8px"><strong>Pro:</strong> O(1) rejection for most tracks; '
        "cache is a single byte per session, invalidated by snapshot version.</p>"
        '<p style="margin-bottom:0"><strong>Con:</strong> When the fast rejection fails, '
        "falls back to O(N+X) linear scan counting non-self tracks.</p>",
        color="green",
    )

    # Waterline vs position diagram
    svg_wl = SVG(840, 300)
    svg_wl.title("Self-Exclusion Strategy Comparison (N=3, publisher has 2 tracks)")

    # Complex waterline approach
    svg_wl.rect(20, 50, 400, 110, fill="#fce8e6", rx=10, stroke="red", stroke_width=1, dash="4 3")
    svg_wl.label(220, 72, "COMPLEX: Waterline Key", size=11, color="#c5221f")

    wl_entries = [("D:95", "green"), ("A*:90", "red"), ("E:85", "green"),
                  ("B*:80", "red"), ("F:75", "green")]
    for i, (label, color) in enumerate(wl_entries):
        x = 40 + i * 75
        svg_wl.rect(x, 88, 68, 28, fill=color, rx=5, opacity=0.8 if color == "green" else 0.5)
        svg_wl.text(x + 34, 106, label, size=9, color="white", weight="bold")

    svg_wl.line(40 + 2 * 75 + 68 + 4, 82, 40 + 2 * 75 + 68 + 4, 122, color="blue", width=2, dash="4 3")
    svg_wl.text(40 + 2 * 75 + 68 + 4, 138, "waterline = E:85", size=9, color="blue", weight="bold")
    svg_wl.text(220, 150, "Select non-self with key >= waterline: D, E, F", size=10, color="#c5221f")

    # Simple position approach
    svg_wl.rect(20, 175, 400, 110, fill="#e6f4ea", rx=10, stroke="green", stroke_width=1, dash="4 3")
    svg_wl.label(220, 197, "SIMPLE: Cached Position", size=11, color="#137333")

    for i, (label, color) in enumerate(wl_entries):
        x = 40 + i * 75
        svg_wl.rect(x, 213, 68, 28, fill=color, rx=5, opacity=0.8 if color == "green" else 0.5)
        svg_wl.text(x + 34, 231, label, size=9, color="white", weight="bold")
        svg_wl.text(x + 34, 254, f"pos {i}", size=8, color="grey-light")

    svg_wl.text(40 + 3 * 75 + 34, 268, "lastSelfPos=3", size=9, color="blue", weight="bold")
    svg_wl.text(220, 278, "Fast reject if pos >= N+lastSelfPos+1 = 7; scan otherwise", size=10, color="#137333")

    # Comparison table on right
    svg_wl.rect(440, 50, 380, 235, fill="white", stroke="grey-border", rx=10, stroke_width=1)
    svg_wl.label(630, 75, "Trade-off Summary", size=13)

    rows = [
        ("Lookup cost:", "O(T) scan for key", "O(1) position check"),
        ("Recompute on:", "non-self rank change", "any snapshot change"),
        ("Storage:", "RankKey (16 bytes)", "uint8 (1 byte)"),
        ("Invariant:", "key-based (stable)", "position-based (volatile)"),
        ("Best case:", "no recompute needed", "O(1) fast rejection"),
        ("Worst case:", "O(T) full scan", "O(N+X) linear scan"),
    ]
    for i, (aspect, complex_val, simple_val) in enumerate(rows):
        y = 100 + i * 28
        svg_wl.text(465, y, aspect, size=10, color="grey", anchor="start", weight="bold")
        svg_wl.text(570, y, complex_val, size=10, color="red", anchor="start")
        svg_wl.text(710, y, simple_val, size=10, color="green", anchor="start")

    doc.diagram(svg_wl.render(),
                "Figure 12: Waterline uses key comparison (position-independent); "
                "cached position uses fast O(1) rejection at the cost of volatility.")

    doc.h3("Deselected Queue: What Simple Gives Up")
    doc.p(
        "The Complex implementation maintains a **deselected queue** (`std::deque`) "
        "per TopNGroup. When a track falls out of top-N, it enters this FIFO queue "
        "rather than being fully evicted. If a selected track is later removed "
        "(PUBLISH_DONE), the queue provides O(1) promotion of the next candidate "
        "without scanning the entire ranked list."
    )
    doc.p(
        "The Simple implementation has **no deselected queue**. When a track is "
        "removed, the system relies on the next snapshot rebuild to promote the "
        "replacement. This is acceptable because:"
    )
    doc.ul([
        "Snapshot rebuilds are fast (the entire snapshot is a small vector, typically < 20 entries).",
        "Track removals (PUBLISH_DONE) are infrequent compared to value updates.",
        "The coalesced flush strategy means the promotion happens at the next flush boundary, "
        "which is typically within milliseconds.",
    ])

    doc.card(
        "Known Behavioral Difference",
        "The `RemoveSelected_PromotesNext` comparison test fails for the Complex "
        "mode because the two implementations differ in **when** and **how** they "
        "promote a replacement after removal. The Simple mode promotes via "
        "snapshot rebuild; the Complex mode promotes via deselected queue or "
        "ranked list scan. The end state is equivalent, but the intermediate "
        "callback sequence differs.",
        color="yellow",
    )

    doc.h3("When to Choose Which")

    doc.table(
        headers=["Scenario", "Recommended", "Why"],
        rows=[
            [
                "Large conferences (1000+ subscribers)",
                b("Simple", "green"),
                "Lock-free reads eliminate egress bottleneck",
            ],
            [
                "High update rate (50+ Hz per publisher)",
                b("Simple", "green"),
                "Coalesced flush avoids per-update recomputation",
            ],
            [
                "Many pub-subscribers (panelists)",
                b("Simple", "green"),
                "O(1) fast rejection reduces self-exclusion cost",
            ],
            [
                "Frequent track churn (PUBLISH_DONE)",
                b("Complex", "blue"),
                "Deselected queue provides O(1) promotion",
            ],
            [
                "Need deselected queue / pause-resume",
                b("Complex", "blue"),
                "Only Complex tracks Deselected state",
            ],
            [
                "Small conferences (< 50 subscribers)",
                b("Either", "grey"),
                "Both perform well at small scale",
            ],
        ],
        escape=False,
    )

    doc.h3("Summary: What Simple Optimizes For")
    doc.p(
        "The Simple design makes a deliberate bet: in large-scale conferencing, "
        "the **number of egress evaluations** (subscribers x tracks) vastly "
        "dominates the **number of ingest updates** (publishers x update rate). "
        "By making the read path lock-free and the write path coalesced, it "
        "optimizes for the common case at the cost of some features (deselected "
        "queue, waterline stability) that matter less at scale."
    )

    # Summary comparison diagram
    svg_sum = SVG(840, 200)
    svg_sum.title("Optimization Priority Spectrum")

    # Spectrum bar
    svg_sum.rect(80, 80, 680, 40, fill="white", stroke="grey-border", rx=20, stroke_width=1.5)

    # Gradient fill (approximate with rects)
    for i in range(34):
        x = 80 + i * 20
        r = int(234 - i * 5.5)
        g = int(67 + i * 4)
        b_val = int(53 + i * 1.5)
        svg_sum.rect(x, 81, 20, 38, fill=f"#{r:02x}{g:02x}{b_val:02x}", rx=0 if 0 < i < 33 else 20, opacity=0.4)

    svg_sum.text(160, 105, "Write-optimized", size=12, color="red", weight="bold")
    svg_sum.text(680, 105, "Read-optimized", size=12, color="green", weight="bold")

    # Markers
    svg_sum.circle(300, 100, 10, fill="red")
    svg_sum.text(300, 70, "Complex", size=12, color="red", weight="bold")
    svg_sum.text(300, 55, "eager thresholds", size=9, color="grey-light")

    svg_sum.circle(600, 100, 10, fill="green")
    svg_sum.text(600, 70, "Simple", size=12, color="green", weight="bold")
    svg_sum.text(600, 55, "lock-free snapshots", size=9, color="grey-light")

    svg_sum.text(420, 148, "Ingest writes: O(tens/sec)", size=11, color="grey")
    svg_sum.text(420, 168, "Egress reads: O(tens of thousands/sec)", size=11, color="grey")
    svg_sum.text(420, 188, "Simple optimizes for the dominant workload", size=11, color="green", weight="bold")

    doc.diagram(svg_sum.render(),
                "Figure 13: The Simple design sits at the read-optimized end of the spectrum, "
                "matching the workload profile of large conferencing relays.")

    # ── Footer ────────────────────────────────────────────────────────────
    doc.hr()
    doc.footer(
        "Simple Top-N Filter Design Document -- moqx `track_filter_v2` branch. "
        "Built with `google_html.py`."
    )

    return doc


if __name__ == "__main__":
    doc = build_doc()
    doc.save("docs/simple_topn_design.html")
