# New stored-caption extraction pass: skipped transcripts (2027-01-02)

This lists every stored transcript that did not yield new claims in the 2027-01-02 extraction run (`scripts/claims/extract.py --source youtube --ids ... --export-parquet`). Only stored transcript text was read; no transcript was fetched or skipped silently.

Run counters: **332 allowed stored transcripts seen**; **0 excluded inside the run** (only the 332 allowed IDs were passed); **2 quality-skipped**; **330 processed**; **327 with new claims**; **3 processed with 0 new claims**; **3,693 new claims** created and **342 duplicate claim candidates** skipped (see appendix). The separate **676** stored transcripts outside the allowed set are excluded by `config/claims_sources.yaml` (`scan: false`) and are listed below with that reason; the flags were not changed.

| Category | Transcripts | Reason |
| --- | ---: | --- |
| Excluded by scan config | 676 | Channel has `scan: false` in `config/claims_sources.yaml` |
| Quality skipped | 2 | Stored transcription quality flag (`empty`, `too_short`) |
| Processed, 0 new claims | 3 | Extractor produced 0 new claims and 0 duplicates |
| **Total skipped** | **681** | |

## Excluded by `config/claims_sources.yaml` scan:false (676)

| Channel | Count |
| --- | ---: |
| ARK Invest | 202 |
| Brooks Trading Course | 197 |
| 美股投资网 | 170 |
| Money or Life 美股频道 | 53 |
| XTrader猫姐美股 | 20 |
| StockTalkwithJay美股 | 19 |
| 牛顿师兄 | 13 |
| 美投讲美股 | 2 |

| Channel | Video ID | Title | Published at | Reason |
| --- | --- | --- | --- | --- |
| ARK Invest | `-RH8u_v17HM` | Mortgage Rates And Falling Oil Prices \| ITK With Cathie Wood | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `-rGnxyZUriY` | The Clawdbot Craze \| The Brainstorm EP 117 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `00eCCGrH7Q4` | Big Ideas 2026: DeFi Applications | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `0AEJnXuqmms` | Bitcoin’s Next Era: Digital Gold, Stablecoins, And Freedom Tech | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `0b-JOmisD_s` | A 30-Year Pattern Reversed: Inflation & AI Outlook \| ITK With Cathie Wood | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `0xdFzlavD8M` | SpaceX And Anthropic Partnership \| The Brainstorm EP 131 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `14BM0NotCf4` | Our Updated Tesla Valuation, Explained | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `184Srnpkkp8` | Robotaxi Rollout \| The Brainstorm EP 107 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `1Z2nKxPwuuQ` | ARK's Bitcoin Price Forecasting Methodology \| The Brainstorm EP 86 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `1xXvA5pkvsc` | Cybersecurity Could Drive The Next AI Wave | 2026-12-07T21:20:07Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `20l7Uwkawug` | Why Some Of America’s Biggest Brands Are Going Driverless | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `304oLDxx30c` | What Quantum Means For Bitcoin’s Future | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `3BGsRu3ve1M` | GPT-5 \| The Brainstorm EP 97 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `3DdcLgUkAjc` | The Trump And Elon Feud \| ITK With Cathie Wood | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `4CX9304WooA` | SpaceX's AI Master Plan | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `4Rir6HADnT8` | Bill Ackman’s Inflation Warning: Cathie Wood’s Response \| In The Know | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `4UYDNognSsE` | CRISPR Therapeutics (CRSP): ARK's Stock Stories | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `4c40sKEipQ8` | Best Of 2025 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `4kxByplIlrI` | Your SpaceX IPO Questions, Answered | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `4m6y6ZYvG84` | Will Robots Take Our Jobs? \| The Brainstorm EP 120 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `4mV199wcs0k` | Revolutionizing E-Commerce: Amazon's 'Buy For Me' \| The Brainstorm EP 85 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `4pyqMU_aPxQ` | Breaking The $100 Genome Barrier: How Ultima Genomics Is Revolutionizing DNA Sequencing | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `5_33zhfy4kk` | A Jarring Employment Report \| ITK With Cathie Wood | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `5awG2VZt0KY` | SpaceX And Blue Origin’s ‘Boom’ \| The Brainstorm EP 134 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `5hhT7Lg1Wt0` | Tasha Keeney: Here's What The Cybercab Changes | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `6KR2rU55DIM` | Did Tesla Just Release The “Perfect" Car? \| The Brainstorm 139 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `6Kslu2bYz4M` | Stablecoins And Circle's IPO \| The Brainstorm EP 91 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `6qamBMfMLTA` | The Bitcoin Bottom: What Cathie Wood Is Watching \| In The Know | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `6weeDYbjKKs` | Give First, Build Communities, And Rethink Mentorship: Brad Feld’s Startup Philosophy | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `77IglVrwWxU` | Tesla Robotaxi Revolution \| The Brainstorm EP 100 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `7Bnd_hwDVdc` | Amazon Just Blocked AI Shopping. Shopify Opened Up \| The Brainstorm 150 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `7GBZ37rmD8s` | Big Ideas 2026: Reusable Rockets | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `7WifpfmIno8` | How Securitize Is Rebuilding Capital Markets With Carlos Domingo | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `7ot5u0mzmXY` | Grok4's Leap And Meta's Strategic Moves \| The Brainstorm EP 94 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `7vlo6rj_bo8` | Stablecoins, Regulation, Mining And 2026 Outlook | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `82IKuUHVQBA` | Did The Midterms Just Break The AI Trade? \| The Brainstorm 157 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `8LPlyogOa_4` | Fully Reusable Rockets With Stoke Space's Devon Papandrew | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `8jiM2bxI1kU` | Can Data Centers Win Over Local Communities? Here's What Cathie Wood Thinks | 2026-12-18T14:01:34Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `8pCBtva7bZ4` | Cathie Wood On Bitcoin's Test Against Gold | 2026-12-05T01:47:50Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `99F0OkPxj4Q` | AI Is Outgrowing Our Own Forecasts \| Big Ideas 2026 Mid-Year Review | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `9C3G9yAHP3Y` | The Tesla of Appliances? Impulse Labs’ CEO Sam D’Amico | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `9PBfmeMGIZU` | Is Apple's Dominance Under Threat? \| The Brainstorm EP 87 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `AF6tK8dZGUM` | Bitcoin's Proposed Post-Quantum Upgrade | 2026-12-17T15:23:28Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `AaU5of9xYaA` | Big Ideas 2026: Distributed Energy | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `Agy_fs-SOWs` | Ramp's Economist Found Cracks In The AI Thesis \| The Brainstorm 156 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `Aq09TDcnnpM` | Megacap Recap \| The Brainstorm EP 130 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `AuXSCYoxIzQ` | Curing Hair Loss With Sean McClain | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `AvK0FwJLJPg` | Did He Reinvent Nuclear Power? | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `B7aoVqHR8oQ` | SpaceX IPO Story Is Bigger Than Rockets \| The Brainstorm EP 133 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `BGLO-lGYceE` | Jobs Stumble—Now What? \| ITK With Cathie Wood | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `BQe-wz4cxqI` | Building An AI Ecosystem With Dmitry Shevelenko From Perplexity | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `Bl6_uF9UstY` | SpaceX Starfall And Apple Price Hikes \| The Brainstorm 138 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `BwXj0Mnt76E` | Pharmaceutical Superintelligence With Alex Zhavoronkov | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `COmxq7bh-fM` | Cathie Wood: The Fed Will Not Tighten In '26 \| In The Know | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `CQbHbn2tkiE` | ARK Stablecoins Research \| 2025 Year-End Review | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `CR1STjbGQJ0` | Mythos And AI Safety \| The Brainstorm EP 127 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `CZeQbypPrm8` | Betting On The Unconventional With Draper Associates’ Andy Tang | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `Cg4x4JNBm3E` | Building The Interoperable Future Of Crypto With LayerZero | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `CuZEWE_b89w` | Bitcoin Treasury Strategies For Public And Private Companies | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `D56_sgiIEEg` | Cathie Wood Thinks Washington Should Hear This | 2026-12-17T13:44:21Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `DMjBsmajUPA` | We Think Bitcoin's Best Days Are Ahead. Here's Why. | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `DcH3FKerB3Y` | Is SaaS Dead? \| The Brainstorm EP 119 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `DqAstqD7Pzc` | Cathie Wood On Bitcoin Volatility And SaaSpocalypse Fears | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `DqFKZ-RNics` | SpaceX (SPCX): ARK's Stock Stories | 2026-12-28T21:41:17Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `E6N0UiuRtxg` | The AI-Powered Brokerage: Public’s Vision For Agentic Investing | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `EDkrFdihxTY` | AI Just Broke A Bitcoin Wallet | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `EO0hMsBPh1w` | Robinhood’s Super App With CEO Vlad Tenev | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `FSzUwnpzF-U` | Why AI May Need Bitcoin | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `FTYluDIYP50` | $60 Billion SpaceX Cursor Deal? \| The Brainstorm EP 129 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `FUdfXNEFmNA` | What Is The Best AI Model In 2026? \| The Brainstorm 140 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `G1XtD7EHmV4` | Cathie Wood: "We Think That Has Miles To Go" | 2026-12-23T18:33:31Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `Gf993NM2X_s` | Kalshi Beats Consensus \| The Brainstorm EP 125 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `H-8rNZxfBlI` | Does Quantum Threaten Bitcoin? \| The Brainstorm EP 112 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `HiX6AxmF500` | Volatility Signals: AI Boom or Bust? \| ITK With Cathie Wood | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `J2ryWnGcwuc` | How Lila Is Redefining Scientific Discovery With Geoffrey von Maltzahn | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `J5SMN4qch_8` | ARK Robotics Research \| 2025 Year-End Review | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `JHKjP8yIZMg` | Anthropic’s S-1, Meta’s $90B, And Elon’s Warning Call \| The Brainstorm 155 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `JJDpk-qKKmA` | AI's Great Job Market Reset \| ITK With Cathie Wood | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `JU3QGvDjq2k` | Don’t Count Out OpenAI In 2027 \| The Brainstorm 163 | 2026-12-23T21:35:34Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `JUi3CrfdcHA` | Big Ideas 2026: AI Infrastructure | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `JV74NSZXv4w` | Big Ideas 2026: The Great Acceleration | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `K4Q0Uztugok` | Government Shutdown \| ITK With Cathie Wood | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `K_D8CMNN7Zg` | Cathie Wood On What Separates Winners In The AI Era | 2026-12-30T15:01:13Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `KbH8C7XOo_Q` | SpaceX To The Moon \| The Brainstorm EP 126 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `KnG7pqewUsQ` | We Believe The Market Has Not Digested The SpaceX Quarter | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `Kr4UpluzkWc` | What’s Going On With AI Stocks? \| The Brainstorm EP 110 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `LhxvadW0AE8` | Fed Fight And Apple Ousts OpenAI \| The Brainstorm EP 116 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `Lw5WDTdjblA` | How Businesses Can Gamify Loyalty With Lucra's Dylan Robbins | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `M2i-FfBMnVg` | From Rolling Recession To Bull Market? \| ITK With Cathie Wood | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `NEx1_Nfv_MQ` | SpaceX And The Historic IPO Wave | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `NWD6r4Cc9KA` | ARK Bitcoin Research \| 2025 Mid-Year Review | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `Ol_Z24Wtv1g` | Big Ideas 2026: Our Key Takeaways | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `Ow4kr_AbEXc` | Live Webinar Recap: Big Ideas 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `P8aZJeFoPM8` | Tesla, xAI, And Digital Optimus \| The Brainstorm EP 123 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `PdVv_vLkUgk` | Is AI Winning The War On Inflation? \| ITK With Cathie Wood | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `Pk3XgEYGBWQ` | Cathie Wood: Did The Market Overreact To The Election? \| In The Know | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `Q2gBVQ7NqyY` | Iran, Oil, And Private Credit Chaos \| ITK With Cathie Wood | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `QFAMHKrvpWs` | Anthropic Is The Fastest Growing Software Company Ever \| The Brainstorm 145 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `QH-iyYyPxUc` | Major Shifts In The AI Landscape \| The Brainstorm EP 115 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `QZG51sS-p0E` | Tesla Cybercab Is Here. Waymo Should Be Worried. \| The Brainstorm 148 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `QbiJVmAUtEQ` | When Will Market Drawdowns Subside? \| ITK With Cathie Wood | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `QiRBGm2fTQg` | A $34.5 Billion Browser? \| The Brainstorm EP 98 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `Qvwc3xwn2vs` | Big Ideas 2026: Tokenized Assets | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `RCkzxZRAnOs` | Cathie Wood: "This Is Shocking" | 2026-12-22T16:16:49Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `RnrgVkoj334` | ARK Tests Tesla Robotaxi | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `S-bIg3nno8U` | Elon Paid $8 Billion For Potentially Dead Airwaves \| The Brainstorm 153 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `S0FHyju1iRs` | AI, Tax Cuts & A New Bull Market?\| ITK With Cathie Wood | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `SCnF2-ZtHQk` | Texting While ‘Driving’ In A Tesla Is… Allowed? \| The Brainstorm EP 109 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `Sb_0V7QtfoY` | The Great Labor Shuffle \| The Brainstorm EP 121 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `T3wezovqMIw` | Building The Neural Software Future With Stephen Balaban | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `TBJs258EBkA` | Tesla Robotaxi VS. Waymo \| The Brainstorm EP 92 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `TCCCsGKiJ9I` | ARK Scaling Blockchains Research \| 2025 Mid-Year Review | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `TFhYalMIu2c` | Leading With Purpose: Personal, Professional And Planet | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `TT9WWRdx34s` | SpaceX And… The Louvre? \| The Brainstorm EP 106 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `TlQCGSkigmw` | One Of Tech’s Worst Drawdowns Since 2003. Is The Bottom In? \| The Brainstorm 159 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `USPtWpKk30o` | The Gemini 3 Debate \| The Brainstorm EP 111 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `V5W2rJ2fi3A` | This Jobs Report Screams Recession. Why We Disagree \| ITK With Cathie Wood | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `VTKPbxhP8jE` | Cathie Wood's Big Ideas 2026 Recap | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `W17X6dOskDw` | Flying Taxis Are Here: ARK x Joby | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `W6ilp7hJSQ4` | Google IO And Open AI’s $6.5 Billion Bet \| The Brainstorm EP 89 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `XWZWiTKqafs` | SpaceX's Starship Flight 13 \| The Brainstorm 142 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `XkbdTUl6caw` | Bryan Johnson Predicts The Year He Stops Aging | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `YrBMPujUcEY` | Big Ideas 2026: Bitcoin | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `Z2M8sxjxxgE` | Booming Jobs Report, Plummeting Market: What's Going On? \| ITK With Cathie Wood | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `Z4EcNtxw62A` | The Age Of Free Food Delivery: Manna Air Delivery With Bobby Healy | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `ZQdk3UFdXGQ` | Inside A Tesla Robotaxi With Cathie Wood | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `_1T-xBmJTtI` | Zuckerberg Admits He Got It Wrong \| The Brainstorm 151 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `_36fHPYjP4I` | FDA Regulation On Gene Therapy \| The Brainstorm EP 96 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `_3cWDhFRm8M` | Elon Musk's $1 Trillion Chip Factory \| The Brainstorm 147 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `_xRVRav3vs8` | Private Money Rises: Tether, Bitcoin, And The Genius Act | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `aBIyBc_XDRE` | I Gave Meta's Muse AI My Bank Accounts \| The Brainstorm 149 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `aGUuL-XfVGY` | Could China Block A Rumored Tesla-SpaceX Merger? \| The Brainstorm 143 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `aNiB3Lm4OWc` | The New Biggest Risk For Cryptography May Be… \| The Brainstorm 160 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `aQ-BxFtxVWE` | Can China’s Kimi K3 Beat OpenAI, Anthropic, And Grok?\| The Brainstorm 141 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `aoh3vLLrNEQ` | Big Ideas 2026 \| Own What's Next | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `b55clJYYWf8` | Robinhood Social & SpaceX \| The Brainstorm EP 101 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `bblV09w2ewU` | AI Meets Biotech: The Future Of Protein Therapeutics With Mike Nally And Jason Silvers | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `bjgy0BVFQx0` | Cathie Wood: This Hasn't Happened Since Before The Depression \| In The Know | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `cekwygfQHCE` | Tesla And SpaceX Called Off The Merger Talks \| The Brainstorm 161 | 2026-12-09T21:00:35Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `cqQNZ_NOP8E` | The Token Economy: AI Infrastructure And The Future Of Compute | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `dvWl5re7eCQ` | We're Under Attack From AI Agents \| The Brainstorm 144 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `e5zZwNfUwO0` | OpenAI’s $1 Trillion Ambition \| The Brainstorm EP 108 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `eUvpzFGyHBo` | Takeaways From The Tariff Turmoil \| ITK With Cathie Wood | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `fRav7Mln28A` | SpaceX IPO, Anthropic Fable 5, And Roku \| The Brainstorm EP 136 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `gJYT51uRikc` | Advanced Micro Devices (AMD): ARK's Stock Stories | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `hQccIpZp998` | The AI Shakeup Has A Message \| The Brainstorm 158 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `hc6JGYC5Zcg` | Apple WWDC, Siri AI, And SpaceX Data Centers \| The Brainstorm EP 135 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `hltPyB7VAsg` | Robinhood’s Event \| The Brainstorm EP 93 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `hoi59k5zh1A` | Tesla (TSLA): ARK's Stock Stories | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `i1RbpuWIt5w` | Mapping The Brain: The Future Of Neuroscience With Dr. Jin Hyung Lee | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `iAv7kEAqgvY` | Ethereum’s Big Moment With Tom Lee | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `iHkGRAPfuUo` | ARK AI Agents Research \| 2025 Mid-Year Review | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `j2k4XDOZv88` | Big Ideas 2026: Multiomics | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `jh7mI-qO5gU` | Big Ideas 2026: AI Productivity | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `jvLjh5aHYpY` | We Ordered A Zipline Drone Delivery. Here's Our Thoughts | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `kT4QS8Hit_k` | From Customer Service To The Classroom – AI Agents Are Coming For It All With Alan Bekker | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `lBXKI94WY8k` | Rebuilding Wall Street On Solana With Solmate | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `lh1SfZju2zM` | Hyperliquid And SpaceX Synthetic Trading \| The Brainstorm EP 132 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `lzfznmNYG7A` | From Meme Coins To Mainstream: Nikil Viswanathan On Crypto’s Infrastructure Shift | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `m5ZHlhh_JLQ` | Big Ideas 2026: AI Consumer Operating System | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `mUQyY0Seejo` | From Dot Com To AI \| The Brainstorm EP 103 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `mXf2fuzw_Y4` | Big Ideas 2026: Autonomous Vehicles | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `nPgoHZpWLPY` | Starship’s Next Test Just Got More Interesting | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `nf3mw4fFccw` | The Future Of Web3 With Sandeep Nailwal | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `ogkUwufF8ns` | Robinhood (HOOD): ARK's Stock Stories | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `oi_D-TnzW4Y` | Prediction Markets Are Revolutionizing Sports Betting \| The Brainstorm EP 99 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `oyE79fgJtiQ` | Coinbase's New App: BASE \| The Brainstorm EP 95 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `pDo5_MRDgXY` | A New Era Of Medicine \| The Brainstorm EP 114 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `prBSc4TAUW0` | SpaceX And xAI Merge \| The Brainstorm EP 118 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `puO3vyB9EWw` | Cathie Wood’s 2027 Outlook For Growth And Inflation | 2026-12-31T15:00:21Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `qv9gJLme1mU` | Elon’s Pay Package \| The Brainstorm EP 105 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `r0Nrvu256bU` | How Have ARK’s Cryptocurrency Predictions Held Up? | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `rFn9mFg1afk` | Space-Based Computing \| The Brainstorm EP 113 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `rM6w5XEuekQ` | The Model Context Protocol \| The Brainstorm EP 84 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `rPk3q0flaPU` | Quantum Risk And Bitcoin: Preparing For A Post-Quantum World | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `rVqXdBqFPJ8` | Robotics Has Advanced Beyond Our Expectations \| Big Ideas 2026 Mid-Year Review | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `r_qG1tZfu84` | Tokenizing US Treasuries With Don Wilson | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `rkcQ7SDfglg` | Some Of The Smartest World Cup Bets Weren't In Sportsbooks \| The Brainstorm 137 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `sOvVYlH9Rgs` | Starship Reached Orbit. Here's the $1B-Revenue-Per-Launch Math \| The Brainstorm 152 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `t1ns5b-PgsY` | Meet The Team - Dan White, CFA | 2026-12-10T15:36:01Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `ttmMf2_l1uY` | Big Ideas 2026: Robotics | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `u5L9oGtwZAU` | From Binance To Beyond: CZ Predicts Crypto’s Next Phase | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `uIYRGYkhSWI` | Speed Running Mary Meeker's AI Trends \| The Brainstorm EP 90 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `urSnavVIkFQ` | Is The Multiomics Thesis Holding Up? Big Ideas 2026 Review | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `vT2TR4W93oI` | A $300,000 Cancer Vaccine Just Worked \| The Brainstorm 146 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `vZDLbWV4Dpk` | AI Debate With Citrini Report Co-Author \| The Brainstorm EP 122 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `wI0fYAkj698` | Still Think Driverless Trucks Are Years Away? | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `wkZzDWkT1T8` | Inside The Starship Flight 15 Catch With Tasha Keeney | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `wka3wH-etHs` | Meta AI Ray-Ban Display Glasses \| The Brainstorm EP 102 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `x76YDSGtDhk` | The C-Suite Vs. The Employees \| The Brainstorm 162 | 2026-12-16T21:30:24Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `xbTzxeaZhlw` | The Real Reason Tesla Announced The Roadster \| The Brainstorm 154 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `xcVaCG8NuQw` | Solana’s Vision For A Decentralized Future With Anatoly Yakovenko | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `xkOB_ekxCVE` | SpaceX's First Public Earnings Call, Q2 Results Explained | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `y1N2mazGCDo` | Terafab: Elon’s Plan To Dominate Semiconductors \| The Brainstorm EP 124 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `y3iQY7DExDg` | Verifying Humanity In An AI World \| The Brainstorm EP 128 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `yaMUotGY5PQ` | Cathie Wood Questions The Inflation Numbers | 2026-12-12T14:47:35Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `yflZ29CqSXQ` | Cathie Wood: This Could Affect Not Only China But The Rest Of The World | 2026-12-15T18:37:35Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `z3nucl3SjFY` | Anyone Can Code With AI \| The Brainstorm EP 88 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `zQFD61TiiaE` | Big Ideas 2026: Autonomous Logistics | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `zUK5cD6R6gU` | AMD And OpenAI \| The Brainstorm EP 104 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `zYVTYKhBbbs` | ARK Reusable Rockets Research \| 2025 Year-End Review | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| ARK Invest | `zqkkKDZVqT0` | A New Year Message From Cathie Wood | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `-EAHMV85g5o` | E-mini S&P 500 Bull Reversal Day - October 1, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `-OCNNTA2Wi8` | SP500 E-mini 5 Min - Gap Down and All Day Bear Trend - July 13, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `-eWE2CQFevQ` | S&P 500 E-mini Gap Up to Resistance, S&C Bear, Evolution into TR Day - August 12, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `-gQ42QTSCFg` | S&P 500 E-mini Sell Vacuum to Support and Wide Trading Range - July 27, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `-yYkzuUinj8` | SP500 E mini 5 Min Bear Spike & Channel Trend from the Open | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `0802triShOo` | Bitcoin Breakout Mode Pattern at the EMA on Daily Chart - July 19, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `0dFG_U9_tYY` | E-mini S&P 500 Bull Trend, then Contracting Triangle - October 26, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `1FpudqJKM3w` | S&P 500 E-mini Trading Range, Bear Breakout, Major Reversal - July 15, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `1tue6_PtSMA` | SP500 E-mini 5 Min - Trading Range Day - June 23, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `24g7YP3oB2k` | E-mini SP500 Cup & Handle Bull Breakout to Trading Range - October 27, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `2PlrrRq_ccE` | E-mini S&P 500 Spike and Bull Channel , Major Trend Reversal - September 30, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `2TfyBdvzKmE` | S&P 500 E-mini Trading Range, then Tight Bear Channel - August 20, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `2gQYZOE6YZs` | S&P500 E-mini Opening Triangle, Rally to New All time High Then Trading Range - April 24, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `3LjL5ohg-Uk` | Brooks Trading Course Testimonial - Charles Lynn | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `3M37OHneEQY` | E-mini S&P 500 Horizontal Trading Range - September 9, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `3VqGUVdonVY` | E mini S&P 500 Bear BO, TTR, 2nd Leg Down, Major Trend Reversal September 18, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `3nbiURdkwso` | SP500 E-mini 5 Min Climactic Bear Trend into Trending Trading Range - Wednesday September 23, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `3xdT7lZx3XA` | E-mini S&P 500 Wedge Top, Selloff then Tight Trading Range - October 2, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `5O9THn2ULxg` | S&P E-mini 500 Small Pullback Bull Trend - May 13, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `5aePP3l5aHE` | E-mini S&P 500 Horizontal Trading Range Day - October 28, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `6vn3wZc8S4Q` | SP500 E mini 5 Min Broad Bear Flag Trading Range Day | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `7xUjKxUIxOs` | E-mini S&P 500 Gap Down and Bear Trend Day - October 30, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `8quV5ldJBOQ` | SP500 E mini 5 Min Trading Range Bull Flag then Bull Breakout | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `9-mrW2Pn6eQ` | SP500 E-mini 5 Min Bear Spike & Channel All Day Trend from Open - November 5, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `92eb5353mSQ` | Price Action Rose Christmas 2026 Special - December 26, 2026 | 2026-12-28T17:48:31Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `9Bn-r-t1haE` | Brooks Trading Course Testimonial - Charlie Denner | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `9JohNeZ0uG4` | S&P500 E-mini Trading Range Day - June 12, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `9mPq00zJGBI` | Bitcoin Bull Breakout for Bull Trend Resumption on Daily - September 20, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `AFQn0JlIBbk` | Watch Al Brooks Trade the Nikkei Live—with Tom Hougaard & Tim Stout | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `AHXKYhwHeZY` | SP500 E-mini 5 Min  Opening Bear Reversal to All Day Trending Trading Range Day - December 10, 2026 | 2026-12-11T14:14:38Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `AJmAVIDxObw` | Bitcoin Possible Test of Bear Breakout Point at $60,000 - December 13th 2026 | 2026-12-13T08:15:18Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `AgQQbcpU7dY` | Bitcoin Weekly Expanding Triangle Testing $50,000 - November 29, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `AijmbI7P5QY` | S&P 500 E-mini Tight Bear Channel, Major Reversal, Trading Range into Close - July 8, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `B5n-b4FdD9I` | Bitcoin Monthly Navigating the 50% Drawdown - May 3, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `BjKtLeeJsLU` | SP500 E-mini 5 Min Trading Range Day - November 12, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `Bkisrmko0lI` | SP500 Emini Gap Up, Double Top Then Upper and Lower Trading Ranges - 10 April 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `BxuXqj9rbK4` | SP500 E-mini 5 Min Bear Spike & Channel to Endless Pullback - September 8, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `C7Mg6ZQveck` | S&P 500 E-mini Trading Range Open and Small PB Bull Trend - July 10, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `CjuuttYfn50` | SP500 E mini Rally to New All time High then Trading Range August 13, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `ClJMg8LUA4g` | S&P 500 E mini Horizontal Trading Range with Wide Swings May 22, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `D607vN_KI3Q` | S&P 500 E-mini Upper Trading Range, Tight Bear Channel, Lower Trading Range - August 5, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `D6JcYgusGd0` | S&P500 E-mini Expanding Triangle in Endless Pullback - December 1, 2026. | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `DbYFnm5zmto` | Bitcoin Daily Wedge Bull Flag at 20 day EMA - September 13, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `DtMDlw6JhZM` | Bitcoin Weekly Testing Support while Targeting $90,000 - October 18, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `EF0nnmfpoQ8` | SP500 E-mini 5 Min Trading Range Day - November 24, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `ENCL5Yk7oKw` | Al Brooks 3 Live Trades from Macau Live Trading Workshop | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `F1mu3D_hjRE` | SP500 E-mini Bear Spike Then Trading Range Day - June 18, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `F7PSq27bKzE` | Bitcoin August is a Bull Breakout and High 3's Follow Through August 30, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `FRbbEerZky8` | S&P 500 E-mini Spike and Channel Bear Trend into Trading Range - June 3, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `GBqA_oKFvmc` | S&P 500 Emini Opening Bear Reversal, Selloff, then Trading Range into Close - May 4, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `GSWVhxBLITw` | S&P 500 E-mini 5-Minute Expanding Triangle Trending Trading Range Day - May 19, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `GgWz2ZnYw1g` | E-mini S&P 500 Wide TR, then Big Bear Breakout - September 16, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `Gl3B-z5VOto` | Bitcoin 6-week bull micro channel ends | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `GrNaksne3kI` | SP500 E-mini 5 Min Climactic Bear Selloff, Bull Reversal & Trading Range Day - October 13, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `H3CjEmT7qEo` | E-mini S&P500 Big Gap Up on Open Then Sideways Trading Range Day - September 11, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `HAluZsJkDgY` | E-mini S&P 500 Bear Channel, Reversal, and Evolution into TR - September 22, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `HSDq1eC_FbU` | S&P 500 E-mini Morning Selloff, Strong Bull Reversal - July 31, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `HhT6nJrodV0` | SP500 E-mini Bear Channel from Open with End of Day Pullback - Monday May 18, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `HldWTykQ-Q0` | SP500 E-mini 5 Min Parabolic Bull Wedge Breakout to Trading Range Day, August 27, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `IF4goiwAAJQ` | S&P500 E-mini Upper and Lower Trading Range - August 6, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `ITYLokJE2d8` | S&P500 Emini Gap Down Opening Range Breakout into Bull Trend Day - April 13, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `IXz7bUsepYg` | SP500 E-mini Small Pullback Bull Trend, Endless Pullback into Close - June 15, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `K1gkeBcj11U` | S&P500 E mini Spike and Channel Bull Trend June 30, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `K9Y1gd4afto` | SP500 E-mini 5 Min Failed MTR to Failed Bull Breakouts - Trading Range - December 2, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `KdQ27pou94g` | E-Mini S&P 500 Relentless Bull Channel - October 9, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `Km68QjR3RE0` | SP500 E-mini 5 Min Trading Range Day Expect Strong Legs to Reverse - August 18, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `KqW9m83wQtI` | S&P 500 E-mini Horizontal Trading Range with Close near Open - May 27, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `L8txZM1GJNA` | S&P 500 E-mini Bull Spike to MM Target, Bear Reversal Then Trading Range - May 29, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `LO4UlWMGKKU` | E-mini S&P 500 Bear Trend, MTR Attempt - September 4, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `LQbZXTggYGs` | SP500 E-mini Spike & Channel Bear Trend to Higher Low Major Trend Reversal - December 30, 2026 | 2026-12-31T07:27:17Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `M0tb9fNBuEE` | Bitcoin July 2026 Monthly Chart is a High 3 Candidate - August 2, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `MaVKttauxmk` | E-mini S&P 500 Strong Bull Breakout, then Trading Range - September 2, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `MfNnC9FJO8I` | S&P 500 E-mini Horizontal TR as Weak Stop Order Buy Triggers on Daily Chart - August 19, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `N-f4i_y3QVU` | SP500 E-mini 5 Min Climactic Bull V Reversal into Trading Range - October 20, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `NH0vXdwz3IA` | Bitcoin Daily at Upper Third of Trading Range 12 April 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `NXz-6vaxnFw` | Bitcoin Outside Up Week pointing to $90,000 - September 6, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `OPKd2NdtOdM` | S&P500 E-mini Gap Down and Broad Bear Channel - November 16, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `OXZ2TMk0sLM` | S&P 500 E-mini Wide Trading Range Inside Day - August 21, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `PYIeMsyqUro` | SP500 E mini Parabolic Bull Trend Then Endless Pullback Trading Range | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `Ps_OD6AXvnI` | S&P 500 E-mini Contracting Triangle Trading Range Day - June 25, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `Q09xEu242Ys` | Bitcoin Bull Follow Through Towards 90K - September 27, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `QUVcu2GILQo` | S&P500 E-mini Small Pullback Bear Trend - June 5, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `RFPNGuq3I8k` | S&P500 E-mini Testing Top of Bear Breakout in Trading Range Day - November 30, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `RK3PsJrDSRE` | Bitcoin Testing Low of Weekly Trading Range and $50,000 - November 22, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `Rd3kC-zDNcA` | SP500 E-mini 5 Min Spike & Broad Bear Channel Day - December 7, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `RmaLQltEZSk` | S&P 500 E-mini Morning Selloff and Bull Reversal into Small Pullback Trend - June 29, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `S-8zP0KNa6A` | E-Mini S&P 500 Lower TR, Bull BO, Upper TR - September 24, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `SDeHkrpjE9M` | SP500 E-mini 5 Min Trading Range Day, Expect Strong Legs to Reverse - August 31, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `SYZ4BbEJhaQ` | Bitcoin Bull Breakout of Bear Flag on Weekly Chart | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `SiMgorQG-VI` | S&P 500 E-mini Spike and Channel Bull Trend Day - May 20, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `SpjZZEgPsO0` | Bitcoin Weekly Testing Bear Flag Breakout Point at $80,000 - April 25, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `Ste3p0AdadE` | S&P 500 E-mini Gap Down, Bull BO, Upper TR, Bear BO, Lower TR - July 17, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `SwuXtV-bnBs` | SP500 E mini 5 Min Repeated Reversals Trading Range Day - December 22, 2026 | 2026-12-23T11:51:07Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `THepdPksN0w` | SP500 E-mini 5 Min  Bull Spike & Channel All Day Trend from the Open - December 17, 2026 | 2026-12-18T10:07:01Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `TkjOx3suuDs` | SP500 E-mini 5 Min - Parabolic Bull Wedge Rally to Trading Range Day - July 14, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `UrPqwipvIZk` | Bitcoin Double Bottom and High 2 at Trading Range Low - July 5, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `VuAlA6YiqI8` | Bitcoin Weekly Bull Surprise - 23 August, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `VvxuP_R1dfw` | S&P 500 E-mini Trading Range Day - August 7, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `WAYsqLvWkwo` | S&P500 E-mini Lower and Upper Trading Ranges in Trending Trading Range Day - April 9, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `WGLpGCKxVWg` | SP500 E-mini Opening Range Bull Breakout Then Broad Bear Channel Reversal - December 11, 2026 | 2026-12-12T07:47:03Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `WPP-eGJwDMA` | SP500 E-mini 5 Min Bull Trend from the Open All Day Trend - November 9, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `WVuCLZo67zQ` | Why Traders Attend the Brooks Live Trading Workshop \| Orlando 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `XBoSTfMnsOE` | S&P 500 E-mini Lower Trading Range, Bull BO, Upper Trading Range - May 21, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `XGleMDgn7Tw` | E-mini S&P 500 Spike and Bull Channel, Bear Reversal, Tight TR - October 19, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `XSZyPuYO3vQ` | Bitcoin Weekly 2nd Leg Down in Major Trading Range | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `Xb5vsAS2qXo` | Bitcoin Weekly Attempt to Test $60,000 Breakout Point - December 27, 2026 | 2026-12-27T09:15:22Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `XxJvfnRUuSc` | S&P 500 E-mini Upper TR, Bear Breakout, Lower TR - August 14, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `YTcfz8XpEZ0` | SP500 E-mini 5min Parabolic Bear Trend to Endless Pullback Trading Range - September 15, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `Yn0JWcFOOSI` | S&P 500 E-mini Rally to Yesterday's High and Strong Reversal Down - July 24, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `Yz_q1hGX1ZQ` | Bitcoin Weekly High 2 Bull Signal Failing - July 26, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `Zo9jWuHgl1Q` | SP500 E mini 5 Min - Bull Spike & Channel Breakout into Trading Range - September 14, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `_fLaQiLKxGo` | S&P500 E-mini 5 Min Spike & Channel Shrinking Bear Stairs Day - November 19, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `_lXBNYS-5S8` | Price Action Rose Trading the 2 minute Chart | 2026-12-14T14:51:34Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `aSOpDodQzgs` | SP500 E-mini 5 Min Opening Buy Climax to All Day Bear Trend - November 2, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `b3acXJLl-NE` | SP500 E-mini 5 Min Trading Range Day With Failed Bull Surprise Bar 2nd Leg Trap - October 8, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `bcp9-WFxefY` | S&P500 E-mini Upper Range, Bear Breakout, Bull Reversal, Sideways into Close - April 23, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `c1wMjbFIPGw` | SP500 E-mini Major Setups Review - December 8, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `cORQMpNps7U` | S&P 500 E mini Broad Horizontal Trading Range after Big Gap Up April 8 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `ckFwqyfgtIc` | S&P 500 E-mini - Tight Bull Channel, Midday Reversal Attempt, Trend Resumption - July 6, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `dRp_SVIIIDI` | E-mini S&P 500 Small Pullback Bear Trend - October 16, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `dgjSkEf5nmw` | E-mini S&P 500 Horizontal TR Near Support on Daily Chart - August 24, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `dyGc_-eNe8o` | Bitcoin Weekly Major Trend Reversal Up | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `eRYD6TNjm1s` | SP500 E-mini 5 Min Cup & Handle Bull Reversal Trading Range Day - October 22, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `f0HhsrAr7gs` | SP500 E-mini 5 Min Bull Spike & Stairs Day - December 16, 2026 | 2026-12-17T05:51:23Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `gH8hTf37YlY` | SP500 Emini 5 Min Bull Spike and Channel Trend Day - August 3, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `gNpVVK72N9g` | Bitcoin Monthly Bear Reversal within Buy Zone - May 31, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `gO-zWma0-64` | SP500 E-mini 5-Min Bull Trend from Open then Bear Reversal then Midday Bull Reversal - June 9, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `gT7KHZP-Ly0` | SP500 E-mini 5 Min Bull Spike and Channel All Day with Bull Trend from Open - August 4, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `geKoPSNbuwM` | S&P 500 E-mini: Climactic bear trend, then broad bull channel - Friday November 13, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `h3dSZyIC11M` | S&P500 E-mini Climactic Bear Selloff then Trading Range - November 17, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `hC-vsjM1SNg` | S&P 500 E-mini Big Gap Up Bull Trend Resumption from Open - May 6, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `hEc4jUUwnw8` | S&P500 E-mini 5 Min Failed Wedge Bear Flag to Trading Range Correction - December 3, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `heRNID4I6eg` | E-mini S&P 500 Buy Vacuum, Strong Reversal, and Tight Trading Range - August 28, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `hjfEjy03ihs` | S&P500 Emini Broad Bull Channel Trading Range Day - April 16, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `hqL21lWCy6Y` | S&P 500 E-mini Trading Range, Bear Breakout, 2nd Leg down - June 17, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `hqOZRpNz1Ew` | SP500 E-mini 5 Min Trading Range Day - Failed Bear and Bull Breakouts, August 26, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `hwW60-iLqTA` | Bitcoin Inside Bar Following Bear Climax June 14, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `iCEA7oCWT20` | Bitcoin Weekly Major Trend Reversal Up Thesis Is Over - November 15, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `jYwqaT0xfRI` | SP500 E-mini EOD Setups Review - Climactic Bull Trend to Trading Range - December 18, 2026 | 2026-12-19T13:17:06Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `jqsmr9JIhXA` | SP500 E mini 5 Min All Day Spike & Channel Bull Trend October 5, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `jy6EA4tzmpY` | SP500 E-mini 5 Min - Spike & Channel Bear Trend Then Minor Bull Reversal | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `kHb8LHJO0DA` | S&P 500 E-mini Bull Spike and Channel Trend - May 28, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `kRsc6UbBgjQ` | S&P 500 E mini Wide Trading Range Day July 22, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `k_s2cqjA3pk` | Price Action Rose Major Setups Review for Monday December 14, 2026 | 2026-12-15T07:56:10Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `kdd5A33jEWI` | SP500 E-mini 5min Head and Shoulders Bottom Reversal to Expanding Triangle - September 17, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `ksi7lBWGJSY` | Bitcoin Bears Testing Bull Micro Channel Strength | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `ktNMpI68y5c` | S&P 500 Emini Bull Trend from the Open Pushing Up to All time High - April 15, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `l00CXLvxRbs` | S&P500 E-mini Bear Stair Step Trending Trading Range Day - August 11, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `lNG9VbnWt78` | S&P 500 E mini Broad Trading Range and Tight Bear Channel July 16, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `lPO0ACVd1wk` | SP500 E-mini FOMC Day Shrinking Bear Stairs to Climactic Bull Reversal - December 9, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `lV7dDWwzH4U` | S&P500 E-mini Broad Bear Channel Working Down from All time High - April 21, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `o0P1SXGzSv0` | S&P500 E-mini Broad Bull Channel Trading Range Day - April 22, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `oDOxGsGul9A` | Bitcoin Weekly Report Double Bottom at $60,000 - June 21, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `oE5zQntuHzQ` | E-mini S&P500 Lower High Major Trend Reversal - October 12, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `ojTJCkMaJYo` | E-mini SP500 Opening Bull V Reversal Spike & Channel Bull Trend Day - October 15, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `oxBtshkgQEo` | S&P500 E-Mini Horizontal Trading Range - April 6 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `p7-CKWLvFXc` | S&P 500 E-mini Bear Breakout, Deep Pullback, 2nd Leg Down - July 29, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `pOxX7hq2MzY` | E-mini S&P 500 Lower TR, Upper TR, Lower TR - October 23, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `pP3V0b_OiYw` | SP500 E-mini 5 Min Spike & Channel Bear Trend Day - November 20, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `pTjtXXlDi_o` | SP500 E-mini Opening Range Spike Down Then Tight Bull Channel - Monday April 20, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `q0OTb-7pvwM` | S&P 500 E-mini Horizontal Tradng Range after Big Gap Down - May 15, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `qEt-JRLEs2Y` | S&P500 E-mini Opening Reversal Spike and Channel Bear Trend June 10, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `qaAjJE4Lh8Q` | SP500 E-mini Broad Bear Channel Stairs Day - December 29, 2026 | 2026-12-30T07:35:21Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `rZf4l8wgS-Q` | E-mini S&P 500 Morning Selloff, Bar 18 Reversal, then Midday Reversal - September 28, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `s6AUR3-Krnc` | Bitcoin Suffers 20% Weekly Decline - Weekend Report June 7, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `sI9nYbFZ4Ww` | SP500 E-mini 5 Min Bull Spike & Channel All Day Trend - December 23, 2026 | 2026-12-24T10:52:21Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `sKBnu-ZognM` | Bitcoin Bear Climax at Major Wedge Bottom - December 20, 2026 | 2026-12-20T14:32:57Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `sg1o5AyswIQ` | E-mini S&P 500 Gap Down, Big Low 2, 2nd Leg Down - September 1, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `shnnTooFzlE` | SP500 E mini 5 Min Trading Range Open to Spike & Channel Bull Trend November 25, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `stNVmCrWx9s` | Bitcoin 5 Consecutive Bear Weekly Bars | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `t1XeCcIbGOA` | Bitcoin Negative Gap in Play | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `tFJ9Yyz9Jgo` | E-mini S&P 500 Two Legged Rally, Bear Reversal, Trading Range - October 6, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `tLE1h8mHIbc` | E-mini S&P 500 Small Pullback Bear Trend - October 14, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `tVcrHjEUOho` | Bitcoin Monthly Reversal Up from Bear Breakout towards $100,000 - November 1, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `tWzUee3dVio` | E-mini S&P 500 Continuing Sideways at Support - August 25, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `tj34v1guoFg` | S&P500 E mini Upper Trading Range, Bear Breakout, Lower Trading Range - June 22, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `txcACrIfPcM` | E-mini S&P 500 Small Pullback Bull Trend - September 21, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `u-DUvYSNHPA` | S&P500 E-mini 5 Min Failed Bull Breakout to Endless Pullback Trading Range - November 23, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `uDDirOjb3xs` | Bitcoin Parabolic Wedge Bottom and Double Bottom on Daily - August 16, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `uLta4_2S5Ys` | Bitcoin Price Action and Cryptographic Security | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `uMor-lnJnQk` | E mini SP500 Bull Trending Trading Range Day | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `v6EAJI0IVjc` | SP500 Gap Down Bull Trending Trading Range Day - December 28, 2026 | 2026-12-29T06:33:41Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `vfathnMCZco` | Bitcoin's Path to $70,000 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `wGvyTrjRp1o` | Bitcoin Transition into a 2nd Leg on Daily Chart July 12, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `wJ4pg25J8yQ` | Bitcoin Monthly Consecutive Bulls towards $100,000 Big Round Number - October 4, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `wYMbk71drXs` | SP500 E-mini Major Setups Review - Bear Channel - December 4, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `w_yG-63bTqc` | S&P 500 E-mini Broad Bear Channel Trading Range Day - April 29, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `woIFyWm5pwk` | E-mini S&P 500 Tight Bull Channel, Late Sell Vacuum and Buy Vacuum - October 21, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `wrpamN6uv4o` | SP500 E-mini 5 Min - Bear Trend Continuation within Trading Range | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `xdv7re9mhPk` | Bitcoin Moving Towards $90,000 Magnet - May 9, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `yKtuRnYsQ1A` | SP500 E mini 5 Min Broad Bull Channel Trading Range Day | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `yOBzIIwJn9Q` | E-mini S&P 500 Bull Trending Trading Range Day - October 7, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `yVmHZJqBUjQ` | SP500 E-mini 5 Min Bear Spike & Broad Channel All Day Trend - December 15, 2026 | 2026-12-16T07:32:24Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `yhqwWSmoISQ` | Bitcoin Fears a Successful Bear Breakout of Double Bottom - June 28, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `yzL9e5d8NcQ` | S&P 500 E-mini Spike and Channel Bull Trend Day - May 8, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `zJZZFQWf3bw` | S&P 500 E-mini Bull Spike and Channel, HH MTR Attempt - May 11, 2026 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Brooks Trading Course | `zhKVLDgGaDE` | SP500 E-mini 5 Min Contracting Triangle Trading Range Day - December 21, 2026 | 2026-12-22T05:56:35Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `-Y-ZbsW1jho` | 一家超级太空公司的诞生 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `-lUixeeoD2E` | 不要购买 SpaceX 股票，除非....... | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `1BBNiCOtk5U` | Ace 再次被封号，恶意举报之下，暂时离开 X | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `1oyOVc-n1r4` | RKLB 跌成狗，Ace带大家去散步！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `2oSYPK0v-VA` | 为什么太空算力时代即将到来，为什么SpaceX是太空的算力之王？ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `6LUZVFIRItg` | 光通讯概念，Ace给你抄答案！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `8wxQASCqPKs` | 仰望星空：投资SpaceX前必看招股书解析！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `AkxFpl7pvOI` | NBIS 财报后暴涨，但是我做了相反的操作，为什么？ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `BTaEuIoN0Q8` | 持续加仓RKLB，为什么重仓NVDA，为什么不看好微软，为什么追高存储，以及七月YTD收益分享！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `BdPdCq6wIDs` | SpaceX投资之路开启，加仓RKLB，长期看好 太空 + AI 板块！VSAT AXTI终于等来上车机会！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `BfvjifiLjLE` | 这家即将上市的芯片公司，挑战Nvdia的霸主地位！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `CHUb-J0Uplk` | 亚洲数据中心新贵 DODC DayOne 深度分析！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `DlhgSMRnj00` | 五月收益很满意，从激进到防守！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `Ep41-bLW408` | 特斯拉 + SpaceX 合并价格推演！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `HPIiiEJqAJ8` | SpaceX IPO 首日买入计划, 波段计划, 风险分析！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `KJ-efTR7WxM` | 下周RKLB财报预测、SATS如何靠卖期权赚钱，以及看多NVDA META MU LITE | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `M1Ovpsbzfdk` | 投资商业太空还有未来吗？低谷即将过去吗？ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `M2ZgqijMW9s` | RKLB CEO 没诚信没能力？大错特错啊！！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `MU98nvlFVa4` | 加息板上钉钉？本周无惧波动，继续保持50%以上收益！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `MpmwlkfaH8I` | 谨慎持有，但不要轻易放弃！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `P-JlHk5Wk7U` | 回调来了，建仓CRCL，加仓NVDA，清仓SATS！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `QKl84PtWZtw` | Ace全职博主一年，收益大公开！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `Quy4wgmyASs` | spaceX 星舰纪录片 04 2026-11 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `SJVLBuUC7e4` | 美股收益大回血，聊聊资本利得税！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `SlTRUpSF7H8` | HIMS 股价复苏需要更多时间 | 2026-12-30T10:45:22Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `Te6A0ZLT4SI` | Bloom Energy 是否值得投资？ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `UE1sRgxf_lA` | SpaceX 纪录片 03 2026 09 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `USsGZ4KEP6Q` | 拥抱AI视频 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `Ux0BOSS77LQ` | RKLB，下一浪会来吗？ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `WMCvc46tric` | 整个太空上市公司中最好的一份一季度财报！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `XDIOiRH1vKQ` | 为什么特斯拉股价可能持续低迷。。。 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `XZWcS7IbKK4` | 请一定试试Grok Bot 🤖 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `_c88CTOlmDA` | RKLB 二季度财报前必看！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `aKYAuGsvkV8` | 太空太热，放慢脚步！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `biiFQjj-pkA` | 坚定持有“老登股”NVDA！RKLB能否守住80，还能回前高吗？以及等待 SpaceX 破发！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `eJeyja5XFU0` | 我为何继续看好HIMS？ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `f4zGqjYWS_Q` | AI 加速药物研发，但你的投资必须谨慎！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `fb7v20mLptA` | 2026-08-12 SpaceX 员工大会视频 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `iu2qnkSOnic` | SpaceX 星舰 Starship 纪录片 #01 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `kWUgRjcxdUQ` | SpaceX 星舰 Starship 纪录片 #02 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `m6QVBGaQUuU` | RKLB接下来股价走势分析, SATS 能否证明自己, 以及我的光通讯仓位阐述! | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `mHPdwMvhwdM` | 又开始加仓RKLB和SPCX了，以及对做空NBIS最后的阐述 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `mHcVnoAN2f8` | Ace驾车去马来西亚新山 vlog | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `oZKiAfWfQso` | 头铁再次看多CRWV，朱雀3回收成功但我仍然无限看好SPCX RKLB | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `ouWLZSrJhGI` | 下一支翻倍的太空公司？ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `pRPHeLrmogA` | RKLB是否有做波段的机会？ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `rbxZ2RLvyRE` | 为什么现在仓位减不下去？ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `rdCTTENKOZg` | HIMS 仍有机会成为百元股票！二季度财报分析有感。 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `reimSuNT90U` | RKLB 中子火箭几乎确认延期后，股价下跌，但是我选择坚持，你呢？ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `s3Xl1LoFIl8` | 为什么我要投资 Anthropic？ | 2026-11-16T08:49:31Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `xjtTqo8Hmsw` | RKLB 现在的价格是否具备长期投资价值？ | 2026-12-19T14:02:16Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `ylGh3T8P_kU` | 加仓SATS 减仓RKLB！SpaceX挑战neocloud企业？光通讯继续高涨！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| Money or Life 美股频道 | `zI7FgigWihI` | RKLB暴涨之后如何操作？以及你相信光吗？ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| StockTalkwithJay美股 | `15PlWjil1i8` | 美联储又要加息了! 美股扛得住吗？英伟达迎来关键转折点 \| Jay金融财经分析 | 2026-12-08T23:06:19Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| StockTalkwithJay美股 | `1EDMROvjb08` | 资本大洗牌 黄金白银去杠杆后 能否止跌企稳？比特币跌破8万大关 但是历史只是在重演？ \| Jay金融财经分析 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| StockTalkwithJay美股 | `3ZdHhdc0zjQ` | 一炮打响 黄金万两？大盘举棋不定 今晚马斯克和川总的访问会擦出火花？\| Jay金融财经分析 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| StockTalkwithJay美股 | `A-kDBduAuw0` | 英伟达迎来生死周！期权异动透露什么信号? \| Jay金融财经分析 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| StockTalkwithJay美股 | `BPwQAYnk5JU` | 美股尾盘跳水 英伟达跌破双底！｜历史正在重演？中期选举年的12月魔咒，2027年1月能否迎来反转？｜Jay金融财经分析 | 2026-12-15T23:36:44Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| StockTalkwithJay美股 | `FlQMwLjRcGE` | 美股熊市生存法则：看清市场周期与仓位管理 \| Jay金融财经分析 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| StockTalkwithJay美股 | `TuUk88vuqkE` | 12月开局至关重要！英伟达能否撑起美股反弹？\| Jay金融财经分析 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| StockTalkwithJay美股 | `U4i_JJS9Yac` | 800亿空头狂砸！美股暴跌后的反弹到底能不能碰？ \| Jay金融财经分析 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| StockTalkwithJay美股 | `VXpXVLStBX4` | 峰回路转! 英伟达过山车模式 大盘冲高 后市能否再创新高？特斯拉何时启动！ \| Jay金融财经分析 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| StockTalkwithJay美股 | `XJLTc0SGTSo` | 【重磅回归】川普马斯克并肩出席 查理柯克追悼会！美国政府关闭风险又现 回调终于要来了吗？ \| Jay金融财经分析 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| StockTalkwithJay美股 | `YeP1QshS17k` | 川普马斯克和解有望？特斯拉盘中冲高！ 中美谈判延续至第二日交谈 芯片板块拉高 AMD发力 \| Jay金融财经分析 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| StockTalkwithJay美股 | `Z23-GMXpuxo` | 英伟达再遭重击！特斯拉合并梦碎，美联储能救市吗？\| Jay金融财经分析 | 2026-12-07T23:42:44Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| StockTalkwithJay美股 | `ZhB1d6WK3dU` | 英伟达重磅发布 标普200日均线防守战 AI交易还能否继续？ \| Jay金融财经分析 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| StockTalkwithJay美股 | `_DBqsZDOnO4` | 英伟达再迎转机！美国司法部释放积极信号，美联储超级周能否迎来反攻？\| Jay金融财经分析 | 2026-12-07T00:53:16Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| StockTalkwithJay美股 | `bb8T9LmW5v8` | Tom Lee复盘十年美股大跌！别跟美联储作对，历史给了我们什么启示？｜Jay金融财经分析 | 2026-12-13T00:16:49Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| StockTalkwithJay美股 | `e9HSo4a6ItM` | 美股再创新高！美联储会议纪要暗藏危险！特斯拉 英伟达 最新路线 比特币破位还是反弹？\| Jay金融财经分析 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| StockTalkwithJay美股 | `grBAHcdWSxQ` | AI下一轮风口，Leopold看到了什么？\| Jay金融财经分析 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| StockTalkwithJay美股 | `jv6I4TO2j4g` | 加息核弹来袭？沃勒警告12月或暴力加息50基点! 英伟达财报后再度回落 AMD AVGO反弹 \| Jay金融财经分析 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| StockTalkwithJay美股 | `lFcwo1t04HU` | 美股绝地反弹! 油价美债收益率双双回落，美联储又错了？英伟达双底保卫战｜Jay金融财经分析 | 2026-12-11T21:11:52Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| XTrader猫姐美股 | `0ZdJxxrj9t8` | 最近不少观点觉得川普关税战是幌子，其实是沛公舞剑，本质在于美国国债，你同意吗？科普下美国国债收益率和价格的关系 #关税战 #美股 #crypto #美国国债 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| XTrader猫姐美股 | `0yO2svnPPaA` | 美股美元美债三杀局面根本原因，风险及后续对策。 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| XTrader猫姐美股 | `1uT9CqVXMJY` | 变盘如期而至，盘后静心，赠一曲沧海一声笑，希望这份琴声能帮大家在紧绷的盘中找回一份清净。祝各位账户长红，心境豁达！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| XTrader猫姐美股 | `2SNgsVq0Law` | 12月22日一周美股复盘，上期说回调真跌了，看熊还是反转？目前市场情况及下周交易关键点；标普SPY；纳斯达克指数QQQ；罗素IWM走势技术分析；英伟达NVDA，比特币BTCUSD；市场当前数据问题等 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| XTrader猫姐美股 | `5kL2vTdHqk0` | 9月14日一周美股复盘，空头全蒸发多方控场；下周降息决议对市场影响；交易计划及大盘关键点；主要指标及个股走势技术分析；SPY标普500；QQQ纳斯达克；TSLA特斯拉；UPST；COIN等；战争与交易 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| XTrader猫姐美股 | `7yDlVhCaEwg` | 7月28日一周美股复盘，股指下跌买力上涨，硬头皮加多仓周五获利；加仓思路分享；本周交易不足分享与反思；下周走势关键；纳指与罗素的负相关；SPX标普纳指NDX；罗素IWM；英伟达；SMCI；美联储及财报 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| XTrader猫姐美股 | `8uwmsWaOsj0` | 26年4月19日一周美股复盘，两周前告知变盘如今新高该收手？存储/光通信还能追吗？大科技集体转势？这只大牛股26年别错过！（没注意怼脸拍了请勿介意）😅 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| XTrader猫姐美股 | `Fete5MnQfYE` | 5月25日一周美股复盘，四月抄底仓位大幅止盈；市场转中偏熊？下周交易要点及注意；SPY标普；QQQ纳斯达克走势技术分析；BTCUSD比特币/TSLA特斯拉/NVDA英伟达/PLTR等；中概股优势和风险 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| XTrader猫姐美股 | `Gaz0j4idCZo` | 8月17日一周美股复盘，创新高后准备开启回调了吗？下周美股交易三个关键点；一只中期好标的；SPY标普500，QQQ纳斯达克；TSLA特斯拉；BTCUSD比特币；COIN及其他走势技术分析；交易心得分享 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| XTrader猫姐美股 | `IV8EuIUdf7M` | 26.12.27美股复盘，上周布局多仓本周大收获！圣诞行情发红包，新年开启大回调？最新多空数据曝光，下周交易只看这点！半导体SOXL｜AI大牛股就它｜BTC走势技术分析 | 2026-12-24T23:11:40Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| XTrader猫姐美股 | `M0KA69Ud0H4` | 2024年3月24日一周美股复盘，本周美股总结及下周趋势展望；SPX继续创新高？理由有三；下周交易注意事项及仓位；十年期美国国债情况预判等。 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| XTrader猫姐美股 | `MyfJ4Xf7L-E` | 对话中概股ETFKraneShares首席投资官Brendan Ahern：中概股春天来临？哪些公司和行业最看好？中概股退市风险？美股港股联动及策略；资产配置方案；关税战下一步重点是啥？最坏时期已过？ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| XTrader猫姐美股 | `Sdd2ohLvvJ4` | 26.12.20美股复盘｜周三重仓出击做多，但最大风险在这！圣诞红包行情能涨到2月份？半导体/AI/存储/光通信满血复活？医疗黑马与Anthropic机会；BTC生死线就这条！ | 2026-12-19T02:11:17Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| XTrader猫姐美股 | `V-po6Bsb6XA` | 美股大跌，想和大家说的心里话。我们每个人都是幸福的，只是我们选择视而不见。 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| XTrader猫姐美股 | `WhICgtJJSa8` | 7月6日一周美股复盘，25年上半年全球市场盘点，美债天花板，美元奇葩；BTC比特币与黄金比肩；美股及资金重点；7月美股交易要点；SPY标普，QQQ纳斯达克；TSLA特斯拉/BTC比特币等走势技术分析 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| XTrader猫姐美股 | `Y3TrLLYbA94` | 25年3月2日美股一周复盘，周五是空头回补典型行情；回调结束了？回调时期该如何交易？小机器人操作总结；SPY标普QQQ纳斯达克指数下周关键点位；BTCUSD比特币走势技术分析；市场回调时期交易心态等 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| XTrader猫姐美股 | `dyvGeG5upcY` | 盘后静心 \| 虎背熊腰撸古琴《青城山下白素贞》：交易和练琴逻辑相同：无需每次精准无误，但需追求每次的专注与精进，接纳遗憾，但求下次精进。与诸君分享并共勉！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| XTrader猫姐美股 | `nbGuC8VG3cQ` | 26年6月21日一周美股复盘，下周美股反转新高还是继续下跌？关键就看这几点；主力资金重点及中线布局是否变化？加密及个股；SpaceX价格虚高？现在能操作吗？ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| XTrader猫姐美股 | `pPRmSsEw_as` | 27.1.3美股复盘｜27年美股大转型只看三点！警惕这里随时失控；半导体遭抛弃？27年主力新宠板块曝光！2026年底为何抛售？SPY标普；QQQ纳斯达克；SOXL半导体；MRNA医疗；ANT等技术分析 | 2027-01-01T01:26:46Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| XTrader猫姐美股 | `pxtAKQxMa0E` | 猫姐交易小课堂（二）为什么市场价格会骗你？交易大师Livermore的生存法则；猫姐“重心算法”模型如何捕捉转势信号？ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 牛顿师兄 | `BkR3ECb_RNw` | SPX进入死亡交叉，美股又要暴跌了吗？哪些板块避险，软件关注哪些公司？ | 2026-12-30T02:17:52Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 牛顿师兄 | `D24jFFyBJCE` | 半导体要回调了么？QQQ走势会复刻8月初的走势么？AMD、INTC、ARM、MU、SNDK观点更新，AMZN、GOOG大跌分析 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 牛顿师兄 | `KKbYuPu-Yeo` | 12月美股到底怎么走？存储又行了？当下的策略是什么？ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 牛顿师兄 | `N--uXNChGG4` | META财报落地，后续市场怎么看？半导体接下来慢慢震荡向上么？ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 牛顿师兄 | `SW7BrPLLDLI` | 特朗普拯救英伟达，半导体后续怎么看？网安、消费、医药、银行怎么看？ | 2026-12-24T02:06:57Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 牛顿师兄 | `SczykzNrT2s` | SPY因为加息预期变化下跌，QQQ还会出现大回调么？SNDK、MRVL、MU暴涨后续怎么看？PANW、CRWD、PLTR后续看法。 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 牛顿师兄 | `T1FHIQjgGnU` | QQQ还会大跌么？半导体补跌后到底怎么走？ORCL、ADBE财报怎么、看？SPCX、TSLA、MU后续怎么看？ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 牛顿师兄 | `Uig83GdGWcc` | QQQ还会大反弹么？半导体会是本周主线么？MU、SNDK、CRWD后续怎么看？ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 牛顿师兄 | `WQoAunESrc8` | QQQ本周会上涨么？半导体利好不断，四五月单边行情再现？加息对SPY、DIA如何影响？MU、SNDK、海力士、INTC怎么看？ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 牛顿师兄 | `_9TtyrW0Z8o` | 美股还会大跌吗？避险板块在哪里？网络安全炒作的主线。 | 2026-12-31T02:12:14Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 牛顿师兄 | `hzEBuQ3RNDg` | 利空落地市场怎么走？科技巨头和半导体操作思路，现在的行情跟之前有什么相似之处？ | 2026-12-10T02:02:29Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 牛顿师兄 | `pSV5Rx4Gtp0` | Michael burry看多，QQQ日内大反弹，后续行情怎么看？散户应该如何应对？ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 牛顿师兄 | `tduXCtjLxMI` | QQQ大反弹来了么？NVDA大涨后续怎么看？半导体软件后续怎么走？海力士、SNDK、INTC后续怎么看？ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美投讲美股 | `ipnnrJgepsI` | 美元重挫10%！贬值潮将至？历史重演！美元资产怎么办？普通人如何应对？ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美投讲美股 | `v_2Q_rdJPf0` | 最担心的来了！AI泡沫破裂？美股还有救吗？ | 2026-11-22T13:00:00Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `-XIks2hUpv0` | 美股 微软、亚马逊、奈飞，哪个最值得抄底？ MSFT AMZN NFLX | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `-Z_GjLRoJrY` | 美股 5月必买四只股 自动驾驶将在今年大爆发！TSLA LYFT PONY | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `0Vz8JDQ46pE` | 美股 AI股集体暴涨背后，看到英伟达的危机，附送其他几只潜力股！IREN NBIS ORCL ...... | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `0qynEZgZPS4` | 美股 特斯拉放弃造新车？背后惊人布局曝光！ TSLA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `1FmvWwmqRIc` | 美股分析 财报前瞻 ASML NFLX TSM | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `1Suq6B5p_u8` | 美股崩盘背后，民主党限制AI，反而会让牛市活得更久！#qqq #spy #spx | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `3--up6JVqEg` | AI正在攻克癌症！疫苗背后隐藏5大产业链，提前挖出这5只美股，才是真正的赢家！#MRNA、MRVI...... | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `36cSxoHicTM` | 美股AMD是否被严重低估？值得抄底吗？ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `3BIuSwO6aLw` | 美股 传PwC辞任英伟达审计！美银警告AI投资或见顶！Token用量暴涨，收入却停滞！#nvda | 2026-12-08T23:22:36Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `40EIMgawkRo` | 两只美股新股推介，潜力巨大！CAI...... | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `43MTTijSJGw` | 美股熊市买入一只抗跌牛股！被市场严重低估的现金流机器！ | 2026-11-26T23:33:40Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `4oz_pfCNtxY` | 美股 巴菲特：60年狂赚4.38万倍回报，制胜法宝是什么？ NVDA AAPL ARM TSLA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `4v8Ghg8jdT0` | 美股 华尔街神秘资金押注1月22日前有黑天鹅事件，127倍暴利引爆金融危机？#spy | 2026-12-29T00:35:32Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `5LGfs0erc2E` | 美股 特斯拉财报 预测分析 TSLA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `5doX1eNiJGg` | 美股要变天？美国经济下行拐点已经出现！ NVDA SPY QQQ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `6JZPmx1CI6E` | 美股 英伟达GTC 大会重磅前瞻！下周资金将疯狂涌向这三个板块！NVDA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `6gt8Q9GhYKc` | 美股深度拆解: SpaceX上市隐藏5大致命风险，马斯克如何化解？#spcx | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `8HfF24g3epI` | 前所未有！散户买爆美股，三大危机信号已亮起！TSLA NVDA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `8RvI0d0xDCY` | 美股 英伟达5月财报预测，万字深度分析报告 NVDA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `8d23x9C6wTo` | 美股投资一家高PE低PS的AI公司，到底存在什么风险？TSLA PLTR SYM .... | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `8hMW5slRpB0` | 美股 巴菲特应该投资英伟达，Meta要拆股？太阳能潜力股是它！ NVDA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `8nWWVrakG58` | 美股 板块轮动软件到硬件，存储回调结束？ 复盘 SPY NVDA SNDK MU AVGO DELL SNOW SPX IGV | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `AnU8MjPYQBA` | 美股财报分析 META、微软、谷歌 GOOG MSFT | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `B1vcqBoWOf4` | 美股 2025最强太空新股上市，是下一个SpaceX，有望超越Figma，RKLB，FireFly！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `B3gH8j3ANtA` | 美股 房地产危机升级！巨头遭集体降级！08年金融风暴将再度上演？ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `B8JjDhZWv9E` | 美股千万别错过 英伟达 10万亿市值潜力！背后逻辑分析！NVDA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `BEa6ZZYC6iw` | 美股 准备抄底两只科技股，HOOD #robinhood | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `BTSo6_m-MKg` | 机构疯狂卖出，散户却加仓，美股会崩吗？英伟达后市分析 NVDA TSLA GOOG META | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `Ba0AtR1f150` | 美股 这家公司有望超越英伟达5万亿市值！NVDA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `BmsKFyXNqJQ` | 美股 英伟达5月财报预测，深度报告，坚定看涨 NVDA AMD SMCI ARM | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `Bn-xmMi0Yj8` | 抓住美股年底AI机会，多只潜力股！NBIS | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `Cdq4SJ-wyRE` | 美股 被严重低估，鲜为人知的一只AI潜力股！巨头抢着跟它合作！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `CyGzw9hO_yE` | 账上只有825亿美元，META竟敢花8250亿美元！债务风险飙升，华尔街开始恐慌 #spy #meta | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `CyqKCFISCNk` | 美股 下一个PLTR HIMS APP如何找？他们都有什么共同点？ #hims | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `D3OrqG6mTK8` | 美股 PLTR和AMD财报预测 深度分析 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `D6I9X6phH3E` | 美股 英伟达2月财报预测，深度报告，业内人士爆料 NVDA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `DETzxjqSBYU` | 美股 9月必买 两只降息利好股！潜力巨大！！！ RKT | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `DU9JIGpcRLM` | 美股 特斯拉下半年潜力巨大，英伟达短期”见顶”， 长期“见底” NVDA TSLA ARM SMCI AMD AVGO MU SPY | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `Ea55q_xZD04` | 黄仁勋辞职！一场精心策划的做空局，资本、权力博弈、董事会！#nvda | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `FF65n4xfA-E` | 2027年美股大变局！我深扒了华尔街十大机构研报，发现了3大机会、3大危机！#spy #qqq #soxl | 2026-12-13T23:00:14Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `GDzegfS0ZPE` | 美股 2026年必买10只股【上集】不为人知的潜力公司 #ONDS #NVDA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `H2xVD4Gn4Oo` | 美股2026年最值得购买的新股IPO，提前把券商账号开好！#spacex | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `Hw-n_D2a9o8` | 巴菲特生前留下的的人生忠告：最好的投资就是投资自己 | 2026-12-02T02:37:14Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `I8utbpzzKjE` | 美股分析 英伟达后市展望，隐忧和利好 NVDA AMD SMCI ARM ALAB | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `IJb9UhUejXo` | 美股 CRCL是否值得抄底？ HOOD要颠覆美股投资的方式！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `IvfxN2FdWeU` | 美股动能指标飙升25%，如果AI行情崩盘买什么？高盛给出的终极防御股票清单！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `JoBRgakmD58` | 美股 2026年必买10只股【下集】不为人知的潜力公司 #INOD #NBIS | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `KIVjnXZ-yvw` | 美股 2025年下半年两大投资主题和个股 CRCL COIN ...... | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `Kb9xrQcvRXE` | 美股 苹果财报预测，是否值得投资？AAPL | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `LTDijrZE3Og` | 特斯拉还能再跌！？从暴跌背后看做空机构资本运作规律！ TSLA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `LmrSAqUhhQw` | 美股 八大科技巨头紧急联合发声！AI正在动摇全球加密体系，下一轮科技投资机会来了？#net | 2026-12-03T23:14:08Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `Lq0dllDxn7Y` | 美股 复盘美国五次科技革命看本质，这一轮AI为何截然不同？ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `M9SThabdQ5o` | 美股 一次全曝光“谷歌AI芯片”最强核心供应商，有哪些公司将利好？GOOG NVDA AVGO ...... | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `N2I2IO5GuoM` | 美国为何如此强大！支撑美股大跌后必涨的理由！NVDA TSLA META GOOG SPY QQQ PLTR | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `NV2Hdck0SXQ` | 美股 机构抛售英伟达，我抄底了 ALAB ARM NVDA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `OU-gD737z4U` | 美股 英伟达本周三财报预测，深度报告 #nvda | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `Of1TyIQyyvk` | 美股 谁在操控美国总统大选，华尔街还是硅谷？ 潜在机会有哪些？DJT TSLA NVDA SPY | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `Oq4rGKAz0Oo` | 美股｜揭秘价值千万的选股逻辑！看懂秒变高手，轻松抓住10倍、100倍潜力股 PLTR HIMS AMD NVDA TSLA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `OzH60C-H_2c` | 美股软件股正在崩盘，市场开始害怕什么？MSFT TEAM PLTR APP DDOG ...... | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `PIPEm64y3BA` | 存储芯片价格回调，美光股价为何背离？Muse将利好这五类公司，收藏好！#meta #mu | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `PlEsuqccHRo` | 2024是AI机器人爆发的元年！OpenAI首个人形机器人Figure NVDA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `PwFC33V1hf4` | 美股分析 除了英伟达，对冲基金布局这些AI产业股 NVDA AMD DELL GME | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `QWXjVbCaExE` | 未来1年最大美股投资机会，深度拆解AI机器人产业链和相关个股！（建议收藏） | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `RCh6v_Ao6mY` | 美股 本周科技巨头财报预测！AMZN GOOGL META AAPL | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `RXdcTIAsPKI` | 美股交易轮动，哈里斯行情崛起，特朗普交易熄火？！ TSLA NVDA AAPL | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `Rg4pjExONsw` | 美股 英伟达8月财报前瞻预测，万字深度报告 NVDA AVGO TSM AMD | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `RouiTjoSqS8` | 美股 英伟达的未来，下周走势，财报前瞻，全网最透彻分析 #nvda | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `S-jQpoOoHAg` | 除了英伟达，这4家AI相关的软硬件公司必买 VRT DELL NVDA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `STxiSPBYjCM` | 美股 黄仁勋独家专访：我怎么看待英伟达后市？ NVDA AMD SMCI | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `Ssm32OI0Ic8` | 美股 我深扒了25座AI数据中心，发现了一个比债务违约更可怕的真相！甲骨文与CRWV还能撑多久？#orcl | 2026-11-29T23:00:31Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `T8P27HZOP5A` | 美股 特朗普交易 必买10只潜力股 DJT CRS TSLA...... | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `TXYUWWanMw0` | 美股 AI进入执行时代，真正的赢家是这两家大公司！#intc #amd | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `Ta2cfg_b-7s` | 美股下一波财富大趋势：AI新药研发崛起！深挖产业链4家公司 TWST | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `TaX5DM5dQlg` | 美股 2026年必买10只股【中集】不为人知的潜力公司 #GLW #RDW #MU | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `V-xJarKQMOI` | 美股崩盘！Anthropic揭开整个AI行业最残酷的真相！#crwv #nbis #amzn #meta | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `V9lpyMJebKA` | 美股 光通信产业链个股机会，千万别错过！ AMD GLW LITE TTMI MRVL AVGO | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `VFjNTOR1-0A` | 美股分析 一份致美国GDP损失20万亿美元的“疯狂”对等关税计划，关税利好股有哪些？ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `VhKSwGiNenI` | 美股AI炒股软件，量化交易分析工具，盯盘 TSLA NVDA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `VkqWoZ8IV0M` | 美股Anthropic上市！机构疯抢6倍，散户却准备跑路！9009亿美元的惊天隐患 #anthropic | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `VuotMltaQQ4` | 美股8月重磅IPO！Bullish与MIAX能否成为下一个CRCL？ BLSH | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `W4aIAw5O9n0` | 美股SpaceX要用420美元收购特斯拉？马斯克到底在下一盘什么棋？#tsla #spcx | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `WIpzpheZc9s` | 美股2025年7月必买两只股，潜力巨大！ AMD 和 ORCL | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `WuNoD1TgViM` | 美股 2026年AI智能体第一股 爆发年，极度利好两家美股公司，已经买入！#net | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `XSRcY1Gu7MM` | 美股分析 AI从云端杀进PC，美股最大机会出现了！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `XVocr3tgGBk` | 美股今天为何暴跌？一场市场融资暴雷！#spy #qqq #spx | 2026-12-11T00:31:44Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `XwWPmXJXFZQ` | 现在投资美股有多危险？5大量化指标，用专业金融数据给你揭晓答案！ TSLA NVDA SPY | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `YGpyoj_CjXg` | 美股量化指标实测：自动识别股票顶部、底部和买入信号！#spy | 2026-12-16T23:30:23Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `Ym-3k9TIMes` | 美股反弹，陷阱还是机会？关税冲击、新一轮衰退要来？川普加关税两个任期有何不同？避险股名单揭晓！AVGO NVDA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `Z4GJgw3PLSU` | 一年357%实盘收益背后：我每天到底在看哪些数据？首次公开我的美股赚钱方法！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `ZHyuuqPVWj4` | 美股分析 下一轮AI核心机会不在GPU，而在“光电”产业链 LITE COHR | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `ZT7mICtHTXk` | 美股 医药板块，10倍股该如何找？共同特征是什么？ERAS TERN | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `ZmzYZxRSp4E` | 美股 核能股暴涨，哪家最值得投资？NNE OKLO LEU SMR CCJ NVDA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `_7iU3ewc57Q` | 美股 英伟达8月财报预测，深度报告，继续看涨 NVDA SMCI TSM AVGO AMD | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `_E8-HHyM1E4` | 美国财政部压低美债利率！是在救美股，还是埋下更大的雷？SPY | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `_dPcX1mkrBU` | 美光财报，华尔街还没看懂这份财报释放隐藏的信号！#mu | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `adDipNpcNyk` | 美股【重磅】美联储闭门会议曝光：川普+鲍威尔联手放行DeFi，加密时代全面开启！谁将吃下AI金融红利？ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `bPh7o-t51Pw` | 美联储再度加息！AI越繁荣，美股反而越危险？2027年投资逻辑正在改变！#spy #qqq | 2026-12-10T00:37:24Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `bs6i808rP6Q` | 美股分析 迪士尼为什么干不过Netflix，华尔街看好苹果Vision Pro AAPL DIS NFLX | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `c3pwCAD5QuI` | 美股 2025年1月必买10只股【下集】不为人知的AI潜力公司 HIMS | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `cGljgwqYBpw` | 美股2025年五大投资主题和估值风险！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `cbSysGWiMfQ` | 换CEO，能否拯救星巴克，走出困境？ SBUX | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `d6wiI9JomYM` | 美股 下一个英伟达，还是史上最大的AI泡沫？彻底看懂2万亿美元的Anthropic！ | 2026-12-24T23:15:28Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `dEy1IJ29Z44` | 美股 别只盯着英伟达了！AI存储硬盘才是最大赢家，四大牛股名单曝光！#wdc #sndk #mu ... | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `dFzJuHz4lUw` | 美股 解密一条公式，让你投资稳定盈利！NVDA TSLA SPY | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `dV0HZAO6WCU` | 每次经济衰退前，这8个信号都提前预警了美股大跌！SPY NVDA TSLA AAPL | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `eL6MufyA3vk` | 美股 AMD 亚马逊 SMCI 财报预测分析 AMZN NVDA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `edoxODS5ykc` | 下一个英伟达是AVGO，博通凭ASIC能打破英伟达AI芯片垄断地位？深度对比AI ASIC和英伟达 NVDA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `fZbrw7BA7Nw` | 美股 英伟达现在这价格有没有泡沫？ NVDA SMCI TSM AMD AVGO | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `fidiOafCskA` | 美股2025年10月必买股，潜力巨大！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `g9ZPlq4h_Uo` | 美股 380亿债务背后，甲骨文背水一战，背后藏着AI危机？ORCL NVDA CIFR | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `hYkriXdDjxQ` | 美股深度分析 女股神佩洛西新开仓一只AI股 TEM | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `hgV2b-r2Kpw` | SpaceX暴涨后估值贵吗？抛售解禁日解析，短期最大风险是什么？#spcx | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `i5vYnzdZrVs` | 美股预测 META、苹果财报，是否会和谷歌一样暴雷？ AAPL GOOG AMD | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `j34CKvFyHq0` | 美股 微软、亚马逊财报藏着大雷？AI订单狂飙，华尔街却开始担心一个问题！#msft #amzn | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `jANuH6L9Zdg` | 美股 2025年必买10只股【中集】不为人知的AI潜力公司 CLS | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `jGLLwF20UHA` | 美股 英伟达推迟10-Q报告，股价暴跌！整个AI资金链更危险！深度分析 #nvda | 2026-12-04T23:00:00Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `jJ4gIHB4j-w` | 美股拉响警报！如果美联储今年不降息 NVDA ARM SMCI DELL AMD AVGO MU TSLA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `jTPrYVTOYkw` | 美股 2025年必买10只股【上集】不为人知的AI潜力公司 #INOD | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `jcL-0J6XtGA` | 美股 量子计算是否存在泡沫？6只量子计算股哪只最有潜力？QUBT QMCO QBTS IONQ RGTI GOOG | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `juacCJpjJJw` | 黄仁勋复职背后的惊天秘密！硅谷周末发生的三件大事，彻底改变了局势 #nvda #spy | 2026-11-24T01:02:23Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `knunaweBO9c` | 美股 规模三年暴增3倍！英伟达押注新赛道！美伊战争背后，利好这3家公司，AI + 卫星 + 数据作战体系 #avgo #nvda | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `ky5qyCQ2t3M` | 美股 马斯克最大赌注：特斯拉Robotaxi，博通仅次于英伟达的牛 TSLA AVGO NVDA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `lTjzl3M1mSo` | 美股 英伟达11月财报预测，太多利空了！ NVDA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `lnTwCQ1n_eE` | 美股4月2日将变盘！交易策略公开，长期看涨的动力因素有哪些？ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `m8oS-DJ-Pkk` | 美股 AI耗电，3只电力能源股必买 CEG VST...... | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `mCqi8JI7_Qk` | 美股 警惕！资金正在疯狂撤离，AI超级周期结束了吗？#mu #sndk #skhynix #spcx | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `mPkk4T_FWsc` | 美股分析 三大利好是否能让英特尔起死回生，值得抄底吗？ INTC TSM NVDA AMD | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `mckxH_GA2Mg` | 黄仁勋访谈：我曾洗厕所、刷盘子到英伟达CEO，任何事情都要全力以赴！ NVDA AVGO | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `mqAE3fkuuwQ` | 美股 我看好的一只AI股，八月必买入！#snow | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `mzNx-o-WzBs` | 特朗普要清仓英特尔去派钱给美国人？苹果折叠手机利好美光和闪迪！下周加息，美股要高位回测？Meta AI 获得华尔街重新定价 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `n13E0mBaKbc` | 美股顶级基金狙击UNH，暴跌背后的真相，是否迎来绝佳抄底机会？像当年NFLX CRWD一样 NVO LLY | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `nhVvshKmozc` | 美股 抄巴菲特作业13年，竟然跑输大盘！散户到底错在哪？#spy #qqq | 2026-12-06T22:30:33Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `o_znBQFrNmU` | 美股 历史经验告诉你该不该抄底特斯拉！川普对其未来估值的影响 TSLA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `ojG5qGte8-U` | 美股2025年度最大新股 CRWV 上市，AI云计算公司深度分析，英伟达亲儿子 NVDA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `paAv9e-pLyo` | 美股深度研报，英伟达2月财报预测 NVDA SMCI AMD ASML AVGO | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `paEC9wpHv3w` | 美股6月必买四只股，全新上市！CRCL 潜力暴涨股啊！ LLY GOOG | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `pd9VR-fIdEw` | 美股这轮暴跌不简单！千万别乱抄底！英特尔、谷歌、Meta、亚马逊，我只看好这一家？ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `plXiea_R17Q` | 美股 深度分析 特斯拉 vs 百度 自动驾驶汽车 Robotaxi，特斯拉入华指日可待 TSLA BIDU #robotaxi | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `po9VTOyroWg` | 揭露美股市场暴跌真相，美国消费者买不动了，美联储降息太晚，酝酿史上最大衰退？！NVDA TSLA SPY QQQ AAPL AMD ARM | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `pze6zsb5CIs` | 美股 英伟达跌到多少才能抄底？为何特朗普必须要让黄仁勋回归？12月4日英伟达生死关 #nvda | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `qmbb7SptNSg` | 美股暴力反弹！315亿美元潜在买盘，标普发出二次见底信号，2027年大反转要来了？#spy #qqq | 2026-12-17T23:21:01Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `rGDctxUitQw` | 美股 英伟达最大风险：垄断！附估值更新 NVDA AMD SMCI ARM ASML | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `rfw08JyFQJo` | 美股今年牛市就靠DeepSeek了，多只受益股和板块深度分析 NVDA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `rlnlOhP-HgY` | 美股 2024年必买五只ETF 人工智能 NVDA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `sAjaaZD7DXk` | 美股 最神秘对冲基金6小时血洗印度股市8000万！105页报告揭秘它操盘具体手法，普通人也能学！NVDA TSLA SPY | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `sFNt8cBzSBg` | 美股2025年7月必买一只AI基建股，翻倍潜力！#NBIS #人工智能 #neoclouds | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `sXVJ0unFGC0` | 美股META财报预测，抄底两只股！NVDA AMZN TSLA GOOG SPY QQQ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `tTpJQmuCZaI` | 美股 2026年五大投资主题！千万别错过！ONDS RDW SPY SPX QQQ TSLA NVDA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `tYkDnV33fWU` | 美股AI基建信用危机，机构警告CRWV违约，NBIS AMD 暴跌 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `uA21cl21GrQ` | 美股 英伟达最强竞争对手要上市，20倍超额认购，值不值买？ #CBRS | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `uigKRhs8OTQ` | 美联储加息只是表面！真正威胁美股的风险正在AI内部爆发！这类股票必须远离！ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `uqzTs_8zjL8` | 美股 英伟达后市分析，解读背后关键数据，被大家忽略的长期风险！NVDA TSM AMD CRWV | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `vH0L7Csz5yQ` | 美股 英伟达危机真的解除了？华尔街却可能犯了一个致命错误！#nvda | 2026-11-25T23:15:08Z | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `vHXCrOtlIXI` | 美股 被低估的存储AI芯片巨头 MU，值得买入 | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `vYDfmaBcfVg` | 美股 英伟达11月财报前瞻预测，深度报告 NVDA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `wC5q_88n2Lg` | 股东起诉黄仁勋和英伟达，FBI介入调查，猎头开始物色人选替换黄仁勋 #nvda | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `wfONotQO6TM` | 美股 前谷歌CEO泄露AI高级机密，英伟达将引爆“抢购潮” NVDA AMD GOOG | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `wr8GLySqIWU` | 特斯拉股价今天为什么暴跌？欧洲销量危机！TSLA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `wvCWF6zz_Bc` | 美股 英伟达变身AI“央行”！1000亿背后谁将是下一波大赢家？IREN NVDA NBIS ORCL WDC | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `xAIW2-5wpc8` | 美股聪明钱抄底这2个方向，美光1亿美元大单押注下周！下周四大科技巨头财报怎么交易？META AAPL MSFT AMZN MU AMD | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `xQHGfAF20c4` | 美股特斯拉即将暴跌，风险预警，最后的逃亡机会！ TSLA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `xhhA7sQ_d9A` | 美股 12月必买一只AI医疗股 HIMS | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `yEPzT-0HgyQ` | 美股 特朗普搞崩英伟达，盘后暴跌6%！是否迎来抄底机会？ NVDA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `yEzBtvHnnMs` | 美股 马斯克做了一笔史上最强的对冲交易！和八年前相比，特朗普政策将有何不同？ TSLA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `yMcHtcfWQWs` | 美股 新开仓小SpaceX，太空股集体暴涨背后的机遇！FLY LUNR VSAT PL | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `yuOT451BsKA` | 美股软件股还有救吗？几大投行研报，揭秘AI能否摧毁SaaS行业 GOOG PLTR MNDY DDOG U | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `z3b-fZX9rW4` | 美股 2025年最强科技股上市，设计软件独角兽Figma深度分析！会是下一个CRCL吗？ | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `zBz6fjWAw0M` | 美股 没有电动车补贴，特斯拉仍旧是赢家 TSLA | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `zHXmDIWysRE` | 被美股市场错杀SaaS公司，是否因AI智能体迎来大反转？ #docn #inod | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |
| 美股投资网 | `zfdNw0Jsh40` | 美股 美国资产的信任崩塌，最后的逃命机会？TSLA NVDA SPY | — | `config/claims_sources.yaml` has `scan: false` for this channel; stored transcript not scanned |

## Quality skipped (2)

| Channel | Video ID | Title | Transcript source | Flags | Reason |
| --- | --- | --- | --- | --- | --- |
| 布欧的量化日记 | `Ku42KIIRYKk` | 天才交易员的第一个策略 \| ETF 配对套利 - 30 行 Python 统计套利实战 | whisper | empty | quality flag: empty; not processed by the extractor |
| 布欧的量化日记 | `xKCQgMS_rPE` | 天才交易员的赔钱策略 \| 币圈期现套利 - 实测年化 0.27% | whisper | empty, too_short | quality flag: empty, too_short; not processed by the extractor |

## Processed with zero new claims (3)

| Channel | Video ID | Title | Transcript source | Claims / duplicates | Reason |
| --- | --- | --- | --- | --- | --- |
| Financial Wisdom | `Ajy131dIdRk` | MY TRADING STRATEGY - An introduction to the group membership. | whisper | 0 / 0 | Processed from stored transcript; extractor produced 0 new claims (no matching rule candidate) |
| Swing Trading and Coffee | `ZPrkIaMiCF8` | Tesla, OpenAI and Google Can't Solve This AI Paradox! 💥 The "Stop Button" | auto | 0 / 0 | Processed from stored transcript; extractor produced 0 new claims (no matching rule candidate) |
| 罗尼的图表 | `wMMpaOhjpz4` | 涨的时候没我 | auto | 0 / 0 | Processed from stored transcript; extractor produced 0 new claims (no matching rule candidate) |

`Ajy131dIdRk` is a group-membership introduction; `ZPrkIaMiCF8` is a Tesla/OpenAI/Google commentary video; `wMMpaOhjpz4` is a 罗尼的图表 clip. None produced a claim matching the rule extractor. They are recorded in `data/claims/processed.json` with `claims: 0`.

## Appendix: transcripts with duplicate claim candidates skipped (189 transcripts, 342 duplicates)

These transcripts were processed and yielded new claims; the duplicate count is candidate claims whose IDs already existed in the claim store and were not written again.

| Channel | Video ID | New claims | Duplicate candidates skipped |
| --- | --- | ---: | ---: |
| Day Trading Geek | `2EyWp3BXyfw` | 28 | 3 |
| Day Trading Geek | `3XSPyW3UH7A` | 23 | 3 |
| Day Trading Geek | `82qZJ6YX8Tk` | 30 | 5 |
| Day Trading Geek | `AGJDDmQPvAU` | 12 | 1 |
| Day Trading Geek | `AUs39Td_C6Q` | 18 | 2 |
| Day Trading Geek | `BWQvLyV9OJE` | 19 | 2 |
| Day Trading Geek | `DD9Sc2kkS08` | 10 | 2 |
| Day Trading Geek | `DuPb0G76Deo` | 1 | 1 |
| Day Trading Geek | `EYt23QYA1OE` | 10 | 2 |
| Day Trading Geek | `I07suefTO8Y` | 34 | 4 |
| Day Trading Geek | `JWT1Db2c1VY` | 17 | 1 |
| Day Trading Geek | `L0JYVmyxcM4` | 16 | 3 |
| Day Trading Geek | `UQOIAOGXE5w` | 9 | 1 |
| Day Trading Geek | `XX6Lkef8hpQ` | 10 | 1 |
| Day Trading Geek | `YpgALTQvxHU` | 13 | 2 |
| Day Trading Geek | `Zgv_5IIyQKM` | 18 | 2 |
| Day Trading Geek | `_Gi85F6dES4` | 28 | 1 |
| Day Trading Geek | `aPGytbIM0EE` | 2 | 1 |
| Day Trading Geek | `c22Dy3dzWSE` | 23 | 2 |
| Day Trading Geek | `c2K83L2yLLs` | 22 | 1 |
| Day Trading Geek | `iDOi5aN_bzA` | 20 | 3 |
| Day Trading Geek | `kY4lysLoc6g` | 7 | 3 |
| Day Trading Geek | `mG2EgkzEpuI` | 18 | 1 |
| Day Trading Geek | `nF16vs_OKKs` | 18 | 3 |
| Day Trading Geek | `omlLPNwDflo` | 17 | 2 |
| Day Trading Geek | `pIxki1jxWdY` | 15 | 1 |
| Day Trading Geek | `pxyvupDPLeI` | 32 | 1 |
| Day Trading Geek | `saTwTz3MAMk` | 21 | 1 |
| Day Trading Geek | `vFG3ZayqFSk` | 22 | 1 |
| Day Trading Geek | `vZgQI6hcbY8` | 14 | 2 |
| Day Trading Geek | `wojcoMnk_8k` | 23 | 3 |
| Day Trading Geek | `xMYiD2mnfc4` | 17 | 3 |
| Day Trading Geek | `xWYe7EEAKxk` | 13 | 1 |
| Swing Trading and Coffee | `-EX5tAIbq18` | 4 | 1 |
| Swing Trading and Coffee | `05t6kVWWm-Y` | 15 | 1 |
| Swing Trading and Coffee | `0Mfrz2kLSzI` | 12 | 1 |
| Swing Trading and Coffee | `0PwMRm_QEP4` | 12 | 2 |
| Swing Trading and Coffee | `1BC4zimyO80` | 13 | 1 |
| Swing Trading and Coffee | `1w00nOOGwjc` | 13 | 1 |
| Swing Trading and Coffee | `3UkepRy4Xok` | 5 | 1 |
| Swing Trading and Coffee | `4ljpTsskmv0` | 15 | 1 |
| Swing Trading and Coffee | `55NdLD5m8v0` | 23 | 3 |
| Swing Trading and Coffee | `5fOIfg_YypM` | 8 | 4 |
| Swing Trading and Coffee | `5y6UHsPFGYA` | 9 | 1 |
| Swing Trading and Coffee | `6-QLeJnT1ZM` | 14 | 1 |
| Swing Trading and Coffee | `7Zkct17fSPg` | 7 | 1 |
| Swing Trading and Coffee | `7suzToQmIhw` | 16 | 1 |
| Swing Trading and Coffee | `8FBL9sP4ipI` | 18 | 3 |
| Swing Trading and Coffee | `8ILwzEqi5-g` | 15 | 3 |
| Swing Trading and Coffee | `8QmTqwE0jBE` | 9 | 1 |
| Swing Trading and Coffee | `8olhkTeXT_I` | 4 | 3 |
| Swing Trading and Coffee | `9jQwZyokoEA` | 4 | 2 |
| Swing Trading and Coffee | `9nGxaOIsT0E` | 8 | 3 |
| Swing Trading and Coffee | `AxkRiY6JS0U` | 6 | 1 |
| Swing Trading and Coffee | `BO_ut-HEIgE` | 6 | 3 |
| Swing Trading and Coffee | `BrwZ5vsO4KM` | 7 | 1 |
| Swing Trading and Coffee | `C9DOoJYj8BI` | 7 | 2 |
| Swing Trading and Coffee | `CIrMmp4YodQ` | 14 | 5 |
| Swing Trading and Coffee | `CZA4JKH5Bnw` | 3 | 1 |
| Swing Trading and Coffee | `CZZpHIKoG8k` | 13 | 2 |
| Swing Trading and Coffee | `DKuT_pd89Lc` | 6 | 1 |
| Swing Trading and Coffee | `DUE2eRp9D1A` | 19 | 2 |
| Swing Trading and Coffee | `DjL9WzIvv70` | 16 | 1 |
| Swing Trading and Coffee | `Drs9wymE37k` | 4 | 2 |
| Swing Trading and Coffee | `E1c3BIJmoxk` | 15 | 3 |
| Swing Trading and Coffee | `E3EsJ0Ex-Lg` | 9 | 2 |
| Swing Trading and Coffee | `E7JTQbJg5Pg` | 11 | 1 |
| Swing Trading and Coffee | `EnQTgtxq0FI` | 14 | 1 |
| Swing Trading and Coffee | `F5O09biSD8o` | 6 | 1 |
| Swing Trading and Coffee | `FUsTxv7SorM` | 15 | 1 |
| Swing Trading and Coffee | `FjthorfiEHQ` | 4 | 2 |
| Swing Trading and Coffee | `GUaWvmCOdZs` | 5 | 2 |
| Swing Trading and Coffee | `J86guvkbGGc` | 11 | 3 |
| Swing Trading and Coffee | `JcIHr0jCapc` | 11 | 3 |
| Swing Trading and Coffee | `K27gaPDCHu8` | 12 | 2 |
| Swing Trading and Coffee | `KKgPjhvzZFk` | 6 | 1 |
| Swing Trading and Coffee | `KQSD3ox8oko` | 6 | 1 |
| Swing Trading and Coffee | `KpcJzjraAvE` | 8 | 4 |
| Swing Trading and Coffee | `LABDXsY9XU8` | 6 | 1 |
| Swing Trading and Coffee | `N2_18W5rMCA` | 14 | 2 |
| Swing Trading and Coffee | `O8lB0_vxyGo` | 7 | 1 |
| Swing Trading and Coffee | `OVsBWv6L4C0` | 9 | 1 |
| Swing Trading and Coffee | `OyO-V_somq4` | 2 | 1 |
| Swing Trading and Coffee | `P8oKCJCanDM` | 6 | 1 |
| Swing Trading and Coffee | `Pcko2BQToRY` | 7 | 2 |
| Swing Trading and Coffee | `PfYYKtIqTqc` | 7 | 1 |
| Swing Trading and Coffee | `QAQIF077SqY` | 12 | 2 |
| Swing Trading and Coffee | `Qn-PS2mUae0` | 4 | 2 |
| Swing Trading and Coffee | `Qwp80559OFs` | 10 | 2 |
| Swing Trading and Coffee | `Runqc508fvg` | 3 | 2 |
| Swing Trading and Coffee | `SoE1Ag9t0HQ` | 9 | 1 |
| Swing Trading and Coffee | `SthldXCTyDw` | 15 | 1 |
| Swing Trading and Coffee | `SwjIEOif6ms` | 7 | 2 |
| Swing Trading and Coffee | `T0Isj1aE6F0` | 9 | 2 |
| Swing Trading and Coffee | `Ur5ZyPWu82U` | 7 | 2 |
| Swing Trading and Coffee | `V2RNW3wPwAw` | 3 | 1 |
| Swing Trading and Coffee | `VGYq6e9oPCs` | 7 | 5 |
| Swing Trading and Coffee | `WMet2QVROLw` | 11 | 2 |
| Swing Trading and Coffee | `Wa9M5KxVTLE` | 2 | 1 |
| Swing Trading and Coffee | `Ws-FM5lr-hI` | 6 | 3 |
| Swing Trading and Coffee | `XXHJ94_lu_I` | 5 | 2 |
| Swing Trading and Coffee | `Y5XzbZK2Acw` | 5 | 1 |
| Swing Trading and Coffee | `YY5Lgg7jLbI` | 8 | 1 |
| Swing Trading and Coffee | `YeCD-C65KPc` | 9 | 1 |
| Swing Trading and Coffee | `YfOgcs8xNk4` | 14 | 1 |
| Swing Trading and Coffee | `YgaZ-HQKXOI` | 16 | 1 |
| Swing Trading and Coffee | `a0wGH7SP7XE` | 11 | 2 |
| Swing Trading and Coffee | `aPGUnwJCyoM` | 2 | 1 |
| Swing Trading and Coffee | `ade3rdVJu4g` | 6 | 1 |
| Swing Trading and Coffee | `ax5H8Exr2SA` | 7 | 1 |
| Swing Trading and Coffee | `bUUuu3xrHnQ` | 8 | 1 |
| Swing Trading and Coffee | `bsPM_qE-esY` | 10 | 2 |
| Swing Trading and Coffee | `cItu_SawaO8` | 27 | 2 |
| Swing Trading and Coffee | `cVEriEganUc` | 7 | 1 |
| Swing Trading and Coffee | `dHAkuwu8ejU` | 15 | 1 |
| Swing Trading and Coffee | `dSe2QOmPGPA` | 11 | 5 |
| Swing Trading and Coffee | `dkc5D4QPrI4` | 4 | 2 |
| Swing Trading and Coffee | `eFyO8iE7yMQ` | 10 | 2 |
| Swing Trading and Coffee | `en1_ISuwbms` | 2 | 2 |
| Swing Trading and Coffee | `f2XflDLmJ9Y` | 13 | 3 |
| Swing Trading and Coffee | `fn_vKAVaO5E` | 9 | 1 |
| Swing Trading and Coffee | `fnefp9sQ7uw` | 5 | 1 |
| Swing Trading and Coffee | `gAVHOsrJLGQ` | 9 | 2 |
| Swing Trading and Coffee | `hiw1HdPxhsA` | 8 | 2 |
| Swing Trading and Coffee | `ipqjrr1YEQo` | 6 | 3 |
| Swing Trading and Coffee | `iumk_dCkcww` | 12 | 1 |
| Swing Trading and Coffee | `j0OkL8U0qD0` | 4 | 1 |
| Swing Trading and Coffee | `j0Y_bvgz_P4` | 8 | 1 |
| Swing Trading and Coffee | `j98M2cl-bZM` | 8 | 3 |
| Swing Trading and Coffee | `jEFcSDdLfRc` | 14 | 3 |
| Swing Trading and Coffee | `jFve1KJH-Is` | 10 | 4 |
| Swing Trading and Coffee | `jVYOAypROUo` | 11 | 2 |
| Swing Trading and Coffee | `k9IwUprRF38` | 9 | 2 |
| Swing Trading and Coffee | `kKh4CpgpAXU` | 2 | 1 |
| Swing Trading and Coffee | `ki01-SctkHU` | 9 | 5 |
| Swing Trading and Coffee | `kmWtufyFAMs` | 15 | 4 |
| Swing Trading and Coffee | `nDshR5iJ5Oc` | 8 | 3 |
| Swing Trading and Coffee | `oRQh4rpESgs` | 2 | 1 |
| Swing Trading and Coffee | `oXcXhWvVc70` | 17 | 1 |
| Swing Trading and Coffee | `odMhhO9P6F8` | 8 | 1 |
| Swing Trading and Coffee | `pQToHTGnGhU` | 10 | 2 |
| Swing Trading and Coffee | `pY0nQdBzfdI` | 3 | 2 |
| Swing Trading and Coffee | `pwgFgBkmeoY` | 10 | 1 |
| Swing Trading and Coffee | `qAv6Id5xKbo` | 6 | 2 |
| Swing Trading and Coffee | `qosmFwvJ_Gg` | 3 | 2 |
| Swing Trading and Coffee | `qvvEVIs-M-A` | 8 | 1 |
| Swing Trading and Coffee | `r1YvFRhutPg` | 18 | 1 |
| Swing Trading and Coffee | `rgFOxmnts-0` | 8 | 1 |
| Swing Trading and Coffee | `rpIN5GUVVxQ` | 10 | 4 |
| Swing Trading and Coffee | `s906KLc9n58` | 3 | 1 |
| Swing Trading and Coffee | `sbMh72QfTmk` | 20 | 1 |
| Swing Trading and Coffee | `suUT83HNniM` | 6 | 1 |
| Swing Trading and Coffee | `tQ99wRIJQMw` | 20 | 1 |
| Swing Trading and Coffee | `tjnXONqoBsc` | 18 | 3 |
| Swing Trading and Coffee | `tkr5kUf8m8U` | 9 | 1 |
| Swing Trading and Coffee | `tzIsUuDyOPE` | 17 | 2 |
| Swing Trading and Coffee | `uAuCxM89tl8` | 15 | 2 |
| Swing Trading and Coffee | `uj5mIke1xpA` | 9 | 2 |
| Swing Trading and Coffee | `v2LbPLuFoMY` | 19 | 1 |
| Swing Trading and Coffee | `vwIrHH-LOws` | 12 | 4 |
| Swing Trading and Coffee | `wCwp6_09yBM` | 16 | 1 |
| Swing Trading and Coffee | `x3eR8Blbwj0` | 8 | 1 |
| Swing Trading and Coffee | `xfJBM-J7kLg` | 12 | 4 |
| Swing Trading and Coffee | `y8LzIyb-SyE` | 9 | 3 |
| Swing Trading and Coffee | `yge-k0KMDSY` | 15 | 1 |
| Swing Trading and Coffee | `zDWsDUsK_nI` | 6 | 2 |
| Trade with Pat | `-MVMCC8YtGg` | 10 | 1 |
| Trade with Pat | `5t0ul7hkFfU` | 13 | 1 |
| Trade with Pat | `DOZqtxmaiRs` | 5 | 2 |
| Trade with Pat | `D_eXsi12rmo` | 2 | 1 |
| Trade with Pat | `DmRFA0cZ0C8` | 14 | 1 |
| Trade with Pat | `FXA4dn3-kr4` | 17 | 2 |
| Trade with Pat | `G2THP1LGPB0` | 13 | 1 |
| Trade with Pat | `HkZ3cjeeqrE` | 23 | 2 |
| Trade with Pat | `IZpcVFFGW1w` | 10 | 2 |
| Trade with Pat | `JL7HdUKRxfI` | 10 | 3 |
| Trade with Pat | `Jw4woeigTYM` | 18 | 2 |
| Trade with Pat | `R9yZSDpdCGE` | 22 | 2 |
| Trade with Pat | `WFRBLxKCtPw` | 8 | 1 |
| Trade with Pat | `ZNL13Ek-QXI` | 10 | 1 |
| Trade with Pat | `c1fwIaOUZzI` | 24 | 2 |
| Trade with Pat | `gd3z9yK8sgg` | 9 | 1 |
| Trade with Pat | `jAGmm1sSlKU` | 10 | 1 |
| Trade with Pat | `kbacCLdZs7w` | 11 | 1 |
| Trade with Pat | `nCBF6wrOKic` | 16 | 1 |
| Trade with Pat | `nkMzaQqpFbw` | 16 | 2 |
| Trade with Pat | `pXCQS19ykJs` | 14 | 2 |
| Trade with Pat | `r2UlvqXJrQQ` | 21 | 1 |
| Trade with Pat | `xlkkSAAHDiM` | 17 | 1 |
