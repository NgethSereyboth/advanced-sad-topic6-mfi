# Executive Delivery & Coaching Script — Nano Banana Edition (14:30 + 0:30 Buffer)
**Presentation:** `presentation/MFI_Topic6_NanoBanana_Edition.pptx` (20 Slides: 15 Main + 5 Q&A)

| Slide | Window | Speaker | Action-Title Focus & Delivery Cue |
| :---: | :---: | :---: | :--- |
| **1** | `0:00–0:30` | **M1** | *Hero Cover:* Stand beside title; sweep hand toward field officer photo; introduce 6-member ownership. |
| **2** | `0:30–1:30` | **M1** | *Paper Bottleneck:* Point to paper ledger desk photo, then 10-day / 18% / 3–5d KPIs + 5 Whys root cause. |
| **3** | `1:30–2:30` | **M1** | *Ecosystem Rich Picture:* Trace left-to-right across isometric illustration (Borrowers → Central Bank). |
| **4** | `2:30–3:30` | **M1** | *MoSCoW & SLAs:* Highlight 14-day offline & 99.99% idempotency; **hand off to M2**. |
| **5** | `3:30–4:45` | **M2** | *As-Is BPMN:* Use Zoom-In red callout to show exact transcription & Friday recon stalls. |
| **6** | `4:45–6:00` | **M2** | *To-Be BPMN:* Contrast green XOR/AND gateways & timer/error boundaries; **hand off to M3**. |
| **7** | `6:00–6:45` | **M3** | *UML Class & Strategy:* Contrast Composition (`AmortizationSchedule`) vs. Aggregation (`CollateralAsset`). |
| **8** | `6:45–7:30` | **M3** | *State-Machine SoD:* Zoom into `PendingApproval -> Approved` `maker_id != checker_id` guard; **hand off to M4**. |
| **9** | `7:30–9:00` | **M4** | *3NF/BCNF ERD:* Highlight `UNIQUE(idempotency_key)` & `CHECK(maker_id <> checker_id)`; **hand off to M5**. |
| **10** | `9:00–10:00` | **M5** | *Architecture Trade-Offs:* Defend "Why" (Outbox vs. LWW, Server Re-Score, S3 WebP) on Nano Banana sync visual. |
| **11** | `10:00–11:00` | **M5** | *GoF & OpenAPI:* Connect Strategy/Factory/Observer/Outbox modules to 15 REST endpoints. |
| **12** | `11:00–12:00` | **M5** | *Security & Cloud:* Point to dual-key Maker-Checker shield & `<5m` RPO Multi-AZ Postgres; **hand off to M6**. |
| **13** | `12:00–13:00` | **M6** | *3-Act Demo & RTM:* Walk through Act 1–3 storyboard & `10/10` pytest / `14/14` Living RTM matrix. |
| **14** | `13:00–14:00` | **M6** | *Prototype Peek View:* Point to live 12.3 KB WebP + SHA-256 (left) & live HTTP 403 SoD block (right). |
| **15** | `14:00–14:30` | **M6** | *Closing Impact:* Deliver 4 impact metrics over closing visual; invite Q&A (`14:30` elapsed). |
| **16–20** | `15:00–20:00` | **All** | *Backup Q&A:* Idempotent Sync (`S16`), Strategy Versioning (`S17`), Deferred SoD (`S18`), WebP/3NF (`S19`), 8-Wk Gates (`S20`). |
