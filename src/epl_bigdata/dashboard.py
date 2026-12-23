"""Tahap 7: Dashboard eksekutif interaktif offline untuk Top-5 Liga Eropa (2021/22–2025/26)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from epl_bigdata.config import ProjectPaths

DASHBOARD_TEMPLATE = r"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>Top-5 Liga Eropa Big Data Analytics (2021/22–2025/26) — Interactive Dashboard</title>
<style>
  :root {
    --bg: #F8FAFC;
    --surface: #FFFFFF;
    --surface-muted: #F1F5F9;
    --border: #E2E8F0;
    --border-strong: #CBD5E1;
    --navy: #0F172A;
    --navy-soft: #334155;
    --muted: #64748B;
    --emerald: #0D9488;
    --emerald-bg: #F0FDFA;
    --crimson: #E11D48;
    --crimson-bg: #FFF1F2;
    --amber: #D97706;
    --amber-bg: #FFFBEB;
    --cyan: #0284C7;
    --ease-out: cubic-bezier(0.23, 1, 0.32, 1);
    --radius-md: 12px;
    --radius-lg: 16px;
    --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.05);
    --shadow-md: 0 8px 24px -6px rgba(15, 23, 42, 0.12), 0 2px 6px rgba(15, 23, 42, 0.05);
  }
  * { box-sizing: border-box; }
  html, body {
    margin: 0; padding: 0; background: var(--bg); color: var(--navy);
    font-family: "Inter", "Segoe UI", system-ui, -apple-system, sans-serif;
    -webkit-font-smoothing: antialiased; line-height: 1.5;
  }
  .num { font-variant-numeric: tabular-nums; }
  header.topbar {
    position: sticky; top: 0; z-index: 40;
    background: rgba(248, 250, 252, 0.92); backdrop-filter: blur(12px);
    border-bottom: 1px solid var(--border);
  }
  .topbar-inner {
    max-width: 1280px; margin: 0 auto; padding: 13px 24px;
    display: flex; align-items: center; justify-content: space-between; gap: 14px; flex-wrap: wrap;
  }
  .brand { display: flex; align-items: center; gap: 12px; }
  .brand-mark {
    width: 38px; height: 38px; border-radius: 10px; background: var(--navy); color: #FFF;
    display: grid; place-items: center; font-weight: 800; font-size: 12px; letter-spacing: -0.02em;
  }
  .brand-title { font-size: 15px; font-weight: 700; letter-spacing: -0.02em; margin: 0; }
  .brand-sub { font-size: 12px; color: var(--muted); margin: 0; }

  nav.tabs {
    position: relative; display: inline-flex; align-items: center;
    background: var(--surface-muted); padding: 4px; border-radius: 11px;
    border: 1px solid var(--border); gap: 2px;
  }
  .tab-pill {
    position: absolute; top: 4px; left: 4px; height: calc(100% - 8px);
    border-radius: 8px; background: var(--surface); box-shadow: var(--shadow-sm);
    pointer-events: none; transition: transform 210ms var(--ease-out), width 210ms var(--ease-out);
  }
  nav.tabs.instant .tab-pill { transition-duration: 0ms; }
  .tab-btn {
    position: relative; z-index: 1; appearance: none; border: 0; background: transparent;
    color: var(--muted); font: inherit; font-size: 12.8px; font-weight: 600;
    padding: 7px 12px; border-radius: 8px; cursor: pointer;
    display: inline-flex; align-items: center; gap: 6px;
    transition: color 150ms var(--ease-out), transform 140ms var(--ease-out);
  }
  .tab-btn .kbd {
    font-size: 10px; font-weight: 600; color: var(--muted);
    background: rgba(15, 23, 42, 0.05); padding: 1px 5px; border-radius: 4px;
  }
  .tab-btn[aria-selected="true"] { color: var(--navy); }
  .tab-btn:active, .action-btn:active, .pill-filter:active { transform: scale(0.97); }
  .action-btn {
    appearance: none; border: 1px solid var(--border-strong); background: var(--surface);
    color: var(--navy); font: inherit; font-size: 12.5px; font-weight: 600;
    padding: 7px 12px; border-radius: 8px; cursor: pointer; display: inline-flex; align-items: center; gap: 6px;
    transition: transform 140ms var(--ease-out), background 150ms ease, border-color 150ms ease;
  }
  .action-btn.active { background: var(--navy); color: #FFF; border-color: var(--navy); }
  @media (hover: hover) and (pointer: fine) {
    .tab-btn:hover { color: var(--navy); }
    .action-btn:hover { border-color: var(--navy-soft); }
    .pill-filter:hover { border-color: var(--navy-soft); color: var(--navy); }
    tr.data-row:hover { background: #F8FAFC; }
  }

  main { max-width: 1280px; margin: 0 auto; padding: 24px 24px 64px; }
  body.present-mode main { max-width: 1420px; padding-top: 16px; }
  .section-panel { display: none; }
  .section-panel.active { display: block; }

  .kpi-grid {
    display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 16px; margin-bottom: 20px;
  }
  @media (max-width: 960px) { .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
  @media (max-width: 560px) { .kpi-grid { grid-template-columns: 1fr; } }
  .kpi-card {
    background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-md);
    padding: 18px 20px; box-shadow: var(--shadow-sm);
    opacity: 0; transform: translateY(8px); animation: kpiReveal 280ms var(--ease-out) forwards;
  }
  .kpi-card:nth-child(1) { animation-delay: 0ms; }
  .kpi-card:nth-child(2) { animation-delay: 45ms; }
  .kpi-card:nth-child(3) { animation-delay: 85ms; }
  .kpi-card:nth-child(4) { animation-delay: 120ms; }
  @keyframes kpiReveal { to { opacity: 1; transform: translateY(0); } }
  .kpi-label { font-size: 11.5px; font-weight: 700; color: var(--muted); text-transform: uppercase; letter-spacing: 0.04em; }
  .kpi-value { font-size: 28px; font-weight: 800; letter-spacing: -0.03em; margin: 5px 0 4px; color: var(--navy); }
  .kpi-value.accent-emerald { color: var(--emerald); }
  .kpi-value.accent-crimson { color: var(--crimson); }
  .kpi-value.accent-amber { color: var(--amber); }
  .kpi-meta { font-size: 12.2px; color: var(--navy-soft); }

  .grid-2 { display: grid; grid-template-columns: 1.35fr 1fr; gap: 18px; margin-bottom: 18px; }
  .grid-2-equal { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; margin-bottom: 18px; }
  @media (max-width: 980px) { .grid-2, .grid-2-equal { grid-template-columns: 1fr; } }
  .card {
    background: var(--surface); border: 1px solid var(--border);
    border-radius: var(--radius-lg); padding: 20px 22px; box-shadow: var(--shadow-sm);
  }
  .card-head {
    display: flex; align-items: flex-start; justify-content: space-between;
    gap: 12px; margin-bottom: 14px; flex-wrap: wrap;
  }
  .card-title { margin: 0; font-size: 16px; font-weight: 700; letter-spacing: -0.015em; }
  .card-sub { margin: 3px 0 0; font-size: 12.4px; color: var(--muted); }
  .pill-group { display: inline-flex; flex-wrap: wrap; gap: 6px; }
  .pill-filter {
    appearance: none; border: 1px solid var(--border); background: var(--surface); color: var(--muted);
    font: inherit; font-size: 11.8px; font-weight: 600; padding: 5px 10px; border-radius: 999px; cursor: pointer;
    transition: transform 140ms var(--ease-out), background 150ms ease, color 150ms ease;
  }
  .pill-filter.active { background: var(--navy); color: #FFF; border-color: var(--navy); }
  .legend { display: flex; flex-wrap: wrap; gap: 14px; font-size: 12px; color: var(--navy-soft); margin-bottom: 8px; }
  .legend-item { display: inline-flex; align-items: center; gap: 6px; font-weight: 600; }
  .swatch { width: 10px; height: 10px; border-radius: 3px; display: inline-block; }
  .chart-wrap { position: relative; width: 100%; overflow: hidden; }
  .chart-wrap svg { width: 100%; height: auto; display: block; }

  .league-badge {
    display: inline-block; font-size: 10.5px; font-weight: 700; padding: 2px 7px;
    border-radius: 999px; color: #FFF;
  }

  #tooltip {
    position: fixed; top: 0; left: 0; z-index: 80; pointer-events: none;
    background: rgba(15, 23, 42, 0.96); color: #F8FAFC; padding: 10px 13px; border-radius: 10px;
    font-size: 12px; line-height: 1.45; box-shadow: var(--shadow-md); min-width: 195px;
    opacity: 0; transform: scale(0.95); transform-origin: top left;
    transition: opacity 130ms var(--ease-out), transform 130ms var(--ease-out);
  }
  #tooltip.visible { opacity: 1; transform: scale(1); }
  #tooltip[data-instant="true"] { transition-duration: 0ms; }
  .tt-title { font-weight: 700; font-size: 12.5px; margin-bottom: 5px; border-bottom: 1px solid rgba(255,255,255,0.14); padding-bottom: 4px; }
  .tt-row { display: flex; justify-content: space-between; gap: 14px; }
  .tt-k { color: #CBD5E1; } .tt-v { font-weight: 700; font-variant-numeric: tabular-nums; }

  .table-controls { display: flex; align-items: center; justify-content: space-between; gap: 10px; margin-bottom: 12px; flex-wrap: wrap; }
  .search-input {
    border: 1px solid var(--border-strong); background: var(--bg); color: var(--navy);
    font: inherit; font-size: 13px; padding: 7px 12px; border-radius: 8px; width: 230px; outline: none;
  }
  .search-input:focus { border-color: var(--emerald); background: var(--surface); }
  .table-scroll { overflow-x: auto; max-height: 440px; border: 1px solid var(--border); border-radius: 10px; }
  table { width: 100%; border-collapse: collapse; font-size: 12.5px; }
  thead th {
    position: sticky; top: 0; background: var(--surface-muted); color: var(--navy-soft);
    font-weight: 700; text-align: left; padding: 10px 11px; border-bottom: 1px solid var(--border);
    white-space: nowrap; cursor: pointer; user-select: none;
  }
  thead th.right, tbody td.right { text-align: right; }
  tbody td { padding: 9px 11px; border-bottom: 1px solid var(--border); white-space: nowrap; }
  tbody tr:last-child td { border-bottom: 0; }

  .insight-list { display: grid; gap: 10px; }
  .insight-box { background: var(--bg); border: 1px solid var(--border); border-radius: 10px; padding: 12px 14px; }
  .insight-tag { display: inline-block; font-size: 10.5px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; padding: 2px 7px; border-radius: 5px; margin-bottom: 5px; }
  .tag-emerald { background: var(--emerald-bg); color: var(--emerald); }
  .tag-amber { background: var(--amber-bg); color: #B45309; }
  .tag-crimson { background: var(--crimson-bg); color: var(--crimson); }
  .tag-navy { background: #E2E8F0; color: var(--navy); }
  .insight-box p { margin: 0; font-size: 13px; color: var(--navy-soft); }

  .funnel-row { margin-bottom: 11px; }
  .funnel-head { display: flex; justify-content: space-between; font-size: 12.4px; font-weight: 600; margin-bottom: 4px; }
  .funnel-track { height: 10px; border-radius: 999px; background: var(--surface-muted); overflow: hidden; }
  .funnel-fill { height: 100%; border-radius: 999px; transition: width 300ms var(--ease-out); }

  footer {
    max-width: 1280px; margin: 16px auto 40px; padding: 0 24px;
    font-size: 12px; color: var(--muted); display: flex; justify-content: space-between; flex-wrap: wrap; gap: 10px;
  }
  @media (prefers-reduced-motion: reduce) {
    *, *::before, *::after { animation-duration: 0.01ms !important; transition-duration: 0.01ms !important; }
  }
</style>
</head>
<body>
<header class="topbar">
  <div class="topbar-inner">
    <div class="brand">
      <div class="brand-mark">EU5</div>
      <div>
        <h1 class="brand-title">Analisis Big Data — Top-5 Liga Eropa (Pasca-COVID)</h1>
        <p class="brand-sub">5 Musim (2021/22–2025/26) · 8.907 Laga · 24 Kolom Statistik · PySpark &amp; Partitioned Parquet</p>
      </div>
    </div>

    <nav class="tabs" id="mainTabs" role="tablist">
      <div class="tab-pill" id="tabPill"></div>
      <button class="tab-btn" role="tab" aria-selected="true" data-tab="overview">5 Liga &amp; Tren <span class="kbd">1</span></button>
      <button class="tab-btn" role="tab" aria-selected="false" data-tab="tactical">Taktikal &amp; Disiplin <span class="kbd">2</span></button>
      <button class="tab-btn" role="tab" aria-selected="false" data-tab="clubs">Klub &amp; Juara <span class="kbd">3</span></button>
      <button class="tab-btn" role="tab" aria-selected="false" data-tab="bigdata">Pipeline &amp; Storage <span class="kbd">4</span></button>
      <button class="tab-btn" role="tab" aria-selected="false" data-tab="methods">Metodologi <span class="kbd">5</span></button>
    </nav>

    <button class="action-btn" id="presentToggle"><span>Mode Presentasi</span><span style="opacity:.65;font-size:11px">[P]</span></button>
  </div>
</header>

<main>
  <!-- TAB 1: OVERVIEW & 5 LEAGUES -->
  <section class="section-panel active" id="panel-overview" role="tabpanel">
    <div class="kpi-grid" id="kpiGrid"></div>

    <div class="grid-2">
      <div class="card">
        <div class="card-head">
          <div>
            <h2 class="card-title">Dinamika Gol 5 Musim Pasca-COVID (2021/22–2025/26)</h2>
            <p class="card-sub">Sorot liga tertentu untuk membandingkan tren antar kompetisi tanpa distorsi COVID</p>
          </div>
          <div class="pill-group" id="leagueTrendFilter"></div>
        </div>
        <div class="legend" id="leagueLegend"></div>
        <div class="chart-wrap" id="trendChart"></div>
      </div>

      <div class="card">
        <div class="card-head">
          <div>
            <h2 class="card-title">Temuan Kunci Lintas Eropa</h2>
            <p class="card-sub">Dihitung eksklusif dari 8.907 pertandingan historis asli</p>
          </div>
        </div>
        <div class="insight-list" id="overviewInsights"></div>
      </div>
    </div>

    <div class="card">
      <div class="card-head">
        <div>
          <h2 class="card-title">Matriks Perbandingan Lengkap Top-5 Liga Eropa (2021/22–2025/26)</h2>
          <p class="card-sub">Produktivitas gol, keunggulan kandang, volume tembakan, efisiensi konversi, dan disiplin</p>
        </div>
      </div>
      <div class="table-scroll" id="leagueTableWrap"></div>
    </div>
  </section>

  <!-- TAB 2: TACTICAL & DISCIPLINE -->
  <section class="section-panel" id="panel-tactical" role="tabpanel">
    <div class="grid-2-equal">
      <div class="card">
        <div class="card-head">
          <div>
            <h2 class="card-title">Volume Tembakan vs Konversi Gol (%)</h2>
            <p class="card-sub">Membandingkan agresivitas tembakan (HS+AS) dengan efektivitas penyelesaian akhir</p>
          </div>
        </div>
        <div class="chart-wrap" id="shotsScatterChart"></div>
      </div>

      <div class="card">
        <div class="card-head">
          <div>
            <h2 class="card-title">Profil Disiplin &amp; Comeback Babak Kedua</h2>
            <p class="card-sub">Kartu kuning, pelanggaran per laga, dan probabilitas comeback tim tertinggal di babak 1</p>
          </div>
        </div>
        <div class="chart-wrap" id="disciplineChart"></div>
      </div>
    </div>

    <div class="grid-2-equal">
      <div class="card">
        <div class="card-head">
          <div>
            <h2 class="card-title">Top 10 Skor Akhir Paling Sering Muncul (8.907 Laga)</h2>
            <p class="card-sub">Distribusi skor penuh Kandang–Tandang di seluruh Top-5 Liga Eropa</p>
          </div>
        </div>
        <div class="chart-wrap" id="scorelineChart"></div>
      </div>

      <div class="card">
        <div class="card-head">
          <div>
            <h2 class="card-title">Metrik Taktikal &amp; Babak Kedua per Liga</h2>
            <p class="card-sub">Persentase gol babak 2, comeback win, serta rata-rata sepak pojok &amp; kartu merah</p>
          </div>
        </div>
        <div class="table-scroll" id="tacticalTableWrap"></div>
      </div>
    </div>
  </section>

  <!-- TAB 3: CLUBS & CHAMPIONS -->
  <section class="section-panel" id="panel-clubs" role="tabpanel">
    <div class="grid-2" style="margin-bottom:18px">
      <div class="card">
        <div class="card-head">
          <div>
            <h2 class="card-title">Klasemen Akumulatif 5 Musim Pasca-COVID (PySpark)</h2>
            <p class="card-sub">Klik header kolom untuk mengurutkan · Filter berdasarkan liga atau pencarian klub</p>
          </div>
        </div>
        <div class="table-controls">
          <input class="search-input" id="clubSearch" type="search" placeholder="Cari klub (mis. Arsenal, Bayern, Real)..." />
          <div class="pill-group" id="clubLeagueFilter"></div>
        </div>
        <div class="table-scroll">
          <table id="clubTable">
            <thead>
              <tr>
                <th data-col="club">Klub</th>
                <th data-col="League">Liga</th>
                <th class="right" data-col="seasons">Msm</th>
                <th class="right" data-col="points">Poin</th>
                <th class="right" data-col="ppg">PPG</th>
                <th class="right" data-col="goal_diff">GD</th>
                <th class="right" data-col="shot_conversion">Conv%</th>
                <th class="right" data-col="home_advantage_ppg_delta">Δ Home</th>
              </tr>
            </thead>
            <tbody id="clubTableBody"></tbody>
          </table>
        </div>
      </div>

      <div class="card">
        <div class="card-head">
          <div>
            <h2 class="card-title">Home Fortress Terkuat Eropa (5 Musim Penuh)</h2>
            <p class="card-sub">Home PPG (hijau) vs Away PPG (merah) · Selisih performa kandang terbesar</p>
          </div>
        </div>
        <div class="chart-wrap" id="fortressChart"></div>
      </div>
    </div>

    <div class="card">
      <div class="card-head">
        <div>
          <h2 class="card-title">25 Gelar Pemuncak On-Pitch (PySpark Window Function)</h2>
          <p class="card-sub"><code>Window.partitionBy("League", "Season").orderBy(points, gd, gf)</code> — murni hasil di lapangan tanpa penalti administratif</p>
        </div>
      </div>
      <div class="table-scroll" id="championsTableWrap"></div>
    </div>
  </section>

  <!-- TAB 4: PIPELINE & STORAGE -->
  <section class="section-panel" id="panel-bigdata" role="tabpanel">
    <div class="grid-2-equal">
      <div class="card">
        <div class="card-head">
          <div>
            <h2 class="card-title">Audit Data Quality &amp; Cleaning Funnel (PySpark)</h2>
            <p class="card-sub">5 kelas anomali simulasi (duplikat, spasi, tanggal rusak, NULL, outlier negatif)</p>
          </div>
        </div>
        <div id="funnelContainer"></div>
        <div class="insight-box" style="margin-top:14px">
          <span class="insight-tag tag-emerald">Hasil Validasi Silver</span>
          <p id="cleaningSummaryNote"></p>
        </div>
      </div>

      <div class="card">
        <div class="card-head">
          <div>
            <h2 class="card-title">Benchmark Storage: CSV vs Parquet vs League/Season</h2>
            <p class="card-sub">24 kolom statistik · 1× warm-up + median 3 run lokal</p>
          </div>
          <div class="pill-group" id="benchDatasetToggle">
            <button class="pill-filter active" data-ds="scaled">Skala 20× (Simulasi)</button>
            <button class="pill-filter" data-ds="real">Data Bersih Riil</button>
          </div>
        </div>
        <div class="chart-wrap" id="benchSizeChart" style="margin-bottom:14px"></div>
        <div class="chart-wrap" id="benchLatencyChart"></div>
      </div>
    </div>

    <div class="card">
      <div class="card-head">
        <div>
          <h2 class="card-title">Tabel Lengkap Benchmark PySpark &amp; Audit Schema Drift</h2>
          <p class="card-sub">Perbandingan ukuran file, Full Multi-League Aggregation, dan Partition Pruning (1 dari 25 partisi)</p>
        </div>
      </div>
      <div class="table-scroll" id="benchTableWrap"></div>
    </div>
  </section>

  <!-- TAB 5: METHODOLOGY -->
  <section class="section-panel" id="panel-methods" role="tabpanel">
    <div class="grid-2-equal">
      <div class="card">
        <div class="card-head">
          <div>
            <h2 class="card-title">Kenapa 5 Musim Pasca-COVID &amp; Top-5 Liga Eropa?</h2>
            <p class="card-sub">Desain arsitektur yang mengatasi bias COVID sekaligus menjaga skala volume &amp; variasi skema</p>
          </div>
        </div>
        <div class="insight-list">
          <div class="insight-box">
            <span class="insight-tag tag-emerald">0% Distorsi COVID</span>
            <p>Musim 2020/21 (stadion tanpa penonton) dikecualikan agar seluruh <strong>8.907 pertandingan (2021/22–2025/26)</strong> berada dalam kondisi stadion normal &amp; era VAR modern yang setara.</p>
          </div>
          <div class="insight-box">
            <span class="insight-tag tag-navy">Schema Drift &amp; Harmonisasi Nyata</span>
            <p>25 file CSV mentah memiliki lebar kolom berubah dari <strong>105 → 132 kolom</strong>, kolom <code>Referee</code> hanya ada di EPL, dan Ligue 1 menyusut dari 20 ke 18 klub sejak 2023/24. Pipeline menyeragamkan semuanya ke <strong>24 kolom bersih</strong> (1 baris dengan stat kosong disaring otomatis saat ingestion).</p>
          </div>
          <div class="insight-box">
            <span class="insight-tag tag-amber">Partisi Hierarkis League/Season</span>
            <p>Berbeda dengan tabel tunggal 1 liga, struktur 5 liga × 5 musim membentuk <strong>25 partisi alami</strong>, memperlihatkan kekuatan nyata *partition pruning* &amp; *column pruning* pada Parquet.</p>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-head">
          <div>
            <h2 class="card-title">Batasan Metodologis (Transparansi Akademik)</h2>
            <p class="card-sub">Poin kritis untuk menjawab pertanyaan dosen secara ilmiah</p>
          </div>
        </div>
        <div class="insight-list">
          <div class="insight-box">
            <span class="insight-tag tag-crimson">Horizon 5 Musim ≠ Tren Jangka Panjang</span>
            <p>Rentang 5 musim sangat ideal untuk <strong>perbandingan lintas liga era modern</strong>, namun terlalu pendek untuk menyimpulkan tren historis puluhan tahun.</p>
          </div>
          <div class="insight-box">
            <span class="insight-tag tag-amber">Skala Sintetis Terpisah Total</span>
            <p>Dataset skala 20× (~176 ribu baris × 24 kolom) dan data kotor simulasi <strong>tidak pernah digunakan</strong> untuk temuan sepak bola — hanya untuk menguji cleaning PySpark &amp; kompresi Parquet.</p>
          </div>
          <div class="insight-box">
            <span class="insight-tag tag-navy">Deskriptif &amp; On-Pitch Only</span>
            <p>Statistik tidak memodelkan xG/kausalitas dan tidak menyertakan pengurangan poin administratif federasi (mis. pengurangan poin Everton/Nottingham Forest/Juventus).</p>
          </div>
        </div>
      </div>
    </div>
  </section>
</main>

<footer>
  <span>Sumber data: Football-Data.co.uk (Top-5 Liga Eropa 2021/22–2025/26) · Penggunaan akademik</span>
  <span id="metaStamp"></span>
</footer>
<div id="tooltip" role="tooltip"></div>

<script>
const METRICS = __METRICS_JSON__;

(function () {
  const { analytics, cleaning, benchmark, ingestion, metadata } = METRICS;
  const k = analytics.kpis;
  const leagues = analytics.leagues;
  const seasons = analytics.seasons;
  const ls = analytics.league_seasons;
  const clubs = analytics.clubs;
  const champions = analytics.champions;
  const scorelines = analytics.scorelines.slice(0, 10);

  const LG_COLORS = {
    "Premier League": "#0D9488",
    "La Liga": "#D97706",
    "Serie A": "#0284C7",
    "Bundesliga": "#E11D48",
    "Ligue 1": "#475569"
  };

  document.getElementById("metaStamp").textContent =
    `Spark ${metadata.spark_version} · 25 Source CSVs · Generated ${metadata.generated_at}`;

  // Origin-aware tooltip with instant subsequent hover
  const tooltip = document.getElementById("tooltip");
  let tooltipOpen = false, closeTimer = null;
  function showTooltip(evt, title, rows) {
    if (closeTimer) { clearTimeout(closeTimer); closeTimer = null; }
    tooltip.dataset.instant = tooltipOpen ? "true" : "false";
    tooltip.innerHTML = `<div class="tt-title">${title}</div>` +
      rows.map(([a, b]) => `<div class="tt-row"><span class="tt-k">${a}</span><span class="tt-v">${b}</span></div>`).join("");
    tooltip.classList.add("visible");
    const rect = tooltip.getBoundingClientRect();
    let x = evt.clientX + 14, y = evt.clientY + 14, ox = "left", oy = "top";
    if (x + rect.width > window.innerWidth - 10) { x = evt.clientX - rect.width - 14; ox = "right"; }
    if (y + rect.height > window.innerHeight - 10) { y = evt.clientY - rect.height - 14; oy = "bottom"; }
    tooltip.style.transformOrigin = `${oy} ${ox}`;
    tooltip.style.left = `${Math.max(8, x)}px`;
    tooltip.style.top = `${Math.max(8, y)}px`;
    tooltipOpen = true;
  }
  function hideTooltip() {
    tooltip.classList.remove("visible");
    closeTimer = setTimeout(() => { tooltipOpen = false; }, 160);
  }

  // Tabs (instant on keyboard, smooth ease-out on click)
  const tabsEl = document.getElementById("mainTabs");
  const pillEl = document.getElementById("tabPill");
  const tabBtns = Array.from(tabsEl.querySelectorAll(".tab-btn"));
  function positionPill(btn, instant) {
    tabsEl.classList.toggle("instant", Boolean(instant));
    pillEl.style.width = `${btn.offsetWidth}px`;
    pillEl.style.transform = `translateX(${btn.offsetLeft - 4}px)`;
  }
  function switchTab(name, viaKey = false) {
    const btn = tabBtns.find(b => b.dataset.tab === name);
    if (!btn) return;
    tabBtns.forEach(b => b.setAttribute("aria-selected", String(b === btn)));
    document.querySelectorAll(".section-panel").forEach(p => p.classList.toggle("active", p.id === `panel-${name}`));
    positionPill(btn, viaKey);
  }
  tabBtns.forEach(b => b.addEventListener("click", () => switchTab(b.dataset.tab, false)));

  const presentBtn = document.getElementById("presentToggle");
  function togglePresent() {
    const active = document.body.classList.toggle("present-mode");
    presentBtn.classList.toggle("active", active);
  }
  presentBtn.addEventListener("click", togglePresent);
  window.addEventListener("keydown", (e) => {
    if (e.target && ["INPUT", "TEXTAREA"].includes(e.target.tagName)) return;
    const map = { "1": "overview", "2": "tactical", "3": "clubs", "4": "bigdata", "5": "methods" };
    if (map[e.key]) switchTab(map[e.key], true);
    else if (e.key.toLowerCase() === "p") togglePresent();
  });
  window.addEventListener("resize", () => {
    const a = tabBtns.find(b => b.getAttribute("aria-selected") === "true");
    if (a) positionPill(a, true);
  });

  // KPI Grid
  const scPq = benchmark.scaled.find(r => r.format === "Parquet");
  const scPart = benchmark.scaled.find(r => r.format.includes("League/Season"));
  const kpiItems = [
    { label: "Total Laga Pasca-COVID", val: k.total_matches.toLocaleString("id-ID"), meta: `5 Liga Eropa · 5 Musim (${ingestion.season_span}) · 0 NULL`, cls: "" },
    { label: "Liga Paling Produktif", val: `${k.top_goal_league_avg.toFixed(2)} gol`, meta: `${k.top_goal_league} · Terendah ${k.lowest_goal_league} (${k.lowest_goal_league_avg.toFixed(2)})`, cls: "accent-crimson" },
    { label: "Keunggulan Kandang", val: `${k.overall_home_win_pct.toFixed(1)}%`, meta: `Tertinggi: ${k.top_home_league} (${k.top_home_league_pct.toFixed(1)}%) · EPL ${k.epl_home_win_pct.toFixed(1)}%`, cls: "accent-emerald" },
    { label: `Parquet (${benchmark.scale_factor}× · 24 Kolom)`, val: `-${scPq.size_reduction_vs_csv_pct.toFixed(1)}%`, meta: `Partition pruning filter +${scPart.filter_speedup_vs_csv_pct.toFixed(1)}% lebih cepat`, cls: "accent-emerald" }
  ];
  document.getElementById("kpiGrid").innerHTML = kpiItems.map(i => `
    <div class="kpi-card">
      <div class="kpi-label">${i.label}</div>
      <div class="kpi-value num ${i.cls}">${i.val}</div>
      <div class="kpi-meta">${i.meta}</div>
    </div>
  `).join("");

  // Overview Insights
  const insights = [
    { tag: "Produktivitas Lintas Liga", cls: "tag-crimson", text: `<strong>${k.top_goal_league}</strong> paling agresif (<strong>${k.top_goal_league_avg.toFixed(2)} gol/laga</strong>), diikuti Premier League (${k.epl_avg_goals.toFixed(2)}), sedangkan <strong>${k.lowest_goal_league}</strong> paling ketat (${k.lowest_goal_league_avg.toFixed(2)}).` },
    { tag: "Efisiensi Tembakan & Disiplin", cls: "tag-amber", text: `Konversi tembakan tertinggi dicatat <strong>${k.top_conv_league}</strong> (${k.top_conv_league_pct.toFixed(1)}%). Kartu kuning tertinggi di <strong>${k.most_cards_league}</strong> (${k.most_cards_league_avg.toFixed(2)}/laga) vs terbersih <strong>${k.cleanest_league}</strong> (${k.cleanest_league_avg.toFixed(2)}).` },
    { tag: "Dominasi Klub Eropa", cls: "tag-emerald", text: `Dari ${k.ever_present_clubs} klub yang tampil penuh 5 musim, <strong>${k.top_ppg_club}</strong> (${k.top_ppg_league}) memimpin rata-rata poin dengan <strong>${k.top_ppg_value.toFixed(2)} PPG</strong> (${k.top_ppg_points} poin).` },
    { tag: "Home Fortress Eropa", cls: "tag-navy", text: `Selisih Home vs Away PPG terbesar dicatat <strong>${k.strongest_fortress_club}</strong> (${k.strongest_fortress_league}, +${k.strongest_fortress_delta.toFixed(2)} PPG), sementara tim tandang terbaik adalah <strong>${k.best_away_club}</strong> (${k.best_away_ppg.toFixed(2)} Away PPG).` }
  ];
  document.getElementById("overviewInsights").innerHTML = insights.map(d => `
    <div class="insight-box"><span class="insight-tag ${d.cls}">${d.tag}</span><p>${d.text}</p></div>
  `).join("");

  // Legend + Trend Filter
  const lgNames = leagues.map(l => l.League);
  document.getElementById("leagueLegend").innerHTML = lgNames.map(lg =>
    `<span class="legend-item"><span class="swatch" style="background:${LG_COLORS[lg]}"></span>${lg}</span>`
  ).join("");
  const tfEl = document.getElementById("leagueTrendFilter");
  tfEl.innerHTML = ["ALL", ...lgNames].map((lg, i) =>
    `<button class="pill-filter ${i === 0 ? "active" : ""}" data-lg="${lg}">${lg === "ALL" ? "Semua 5 Liga" : lg}</button>`
  ).join("");

  const seasonLabels = seasons.map(s => s.Season);
  function renderTrendChart(focusLg = "ALL") {
    const el = document.getElementById("trendChart");
    const W = 740, H = 305, m = { t: 18, r: 24, b: 36, l: 42 };
    const pw = W - m.l - m.r, ph = H - m.t - m.b;
    const minY = 2.35, maxY = 3.45;
    const xPos = i => m.l + (i / (seasonLabels.length - 1)) * pw;
    const yPos = v => m.t + (1 - (v - minY) / (maxY - minY)) * ph;

    const lines = lgNames.map(lg => {
      const pts = seasonLabels.map((sc, i) => {
        const rec = ls.find(r => r.League === lg && r.Season === sc);
        return { x: xPos(i), y: yPos(rec.avg_goals), rec };
      });
      const dim = focusLg !== "ALL" && focusLg !== lg;
      const dPath = pts.map((p, i) => `${i === 0 ? "M" : "L"}${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(" ");
      return `
        <g opacity="${dim ? 0.16 : 1}">
          <path d="${dPath}" fill="none" stroke="${LG_COLORS[lg]}" stroke-width="${focusLg === lg ? 3.4 : 2.3}"/>
          ${pts.map(p => `<circle class="t-pt" data-lg="${lg}" data-sc="${p.rec.Season}" cx="${p.x.toFixed(1)}" cy="${p.y.toFixed(1)}" r="${focusLg === lg ? 5.5 : 4.2}" fill="${LG_COLORS[lg]}" stroke="#FFF" stroke-width="1.5" style="cursor:pointer"/>`).join("")}
        </g>
      `;
    }).join("");

    el.innerHTML = `
      <svg viewBox="0 0 ${W} ${H}">
        ${[2.4, 2.6, 2.8, 3.0, 3.2, 3.4].map(v => `
          <line x1="${m.l}" x2="${W - m.r}" y1="${yPos(v)}" y2="${yPos(v)}" stroke="#E2E8F0"/>
          <text x="${m.l - 8}" y="${yPos(v) + 4}" text-anchor="end" font-size="10.5" fill="#64748B">${v.toFixed(1)}</text>
        `).join("")}
        ${seasonLabels.map((sc, i) => `<text x="${xPos(i)}" y="${H - 10}" text-anchor="middle" font-size="11" font-weight="600" fill="#475569">${sc}</text>`).join("")}
        ${lines}
      </svg>
    `;
    el.querySelectorAll(".t-pt").forEach(c => {
      c.addEventListener("mousemove", (evt) => {
        const rec = ls.find(r => r.League === c.dataset.lg && r.Season === c.dataset.sc);
        showTooltip(evt, `${rec.League} · ${rec.Season}`, [
          ["Avg Gol / Laga", rec.avg_goals.toFixed(2)],
          ["Menang Kandang", `${(rec.home_win_share * 100).toFixed(1)}%`],
          ["Tembakan / Laga", rec.avg_shots.toFixed(1)],
          ["Konversi Gol", `${(rec.shot_conversion * 100).toFixed(1)}%`],
          ["BTTS", `${(rec.btts_share * 100).toFixed(1)}%`]
        ]);
      });
      c.addEventListener("mouseleave", hideTooltip);
    });
  }
  tfEl.querySelectorAll(".pill-filter").forEach(b => b.addEventListener("click", () => {
    tfEl.querySelectorAll(".pill-filter").forEach(x => x.classList.remove("active"));
    b.classList.add("active");
    renderTrendChart(b.dataset.lg);
  }));
  renderTrendChart("ALL");

  // Full 5-League Table
  document.getElementById("leagueTableWrap").innerHTML = `
    <table>
      <thead><tr>
        <th>Liga</th><th class="right">Laga</th><th class="right">Gol/Laga</th><th class="right">Home%</th><th class="right">Draw%</th><th class="right">Away%</th>
        <th class="right">Home GD</th><th class="right">Shots</th><th class="right">Conv%</th><th class="right">Kartu Kuning</th><th class="right">BTTS%</th>
      </tr></thead>
      <tbody>
        ${leagues.map(l => `
          <tr class="data-row">
            <td><span class="league-badge" style="background:${LG_COLORS[l.League]}">${l.League}</span></td>
            <td class="right num">${l.matches.toLocaleString("id-ID")}</td>
            <td class="right num"><strong>${l.avg_goals.toFixed(2)}</strong></td>
            <td class="right num">${(l.home_win_share * 100).toFixed(1)}%</td>
            <td class="right num">${(l.draw_share * 100).toFixed(1)}%</td>
            <td class="right num">${(l.away_win_share * 100).toFixed(1)}%</td>
            <td class="right num">+${l.avg_home_goal_diff.toFixed(2)}</td>
            <td class="right num">${l.avg_shots.toFixed(1)}</td>
            <td class="right num"><strong>${(l.shot_conversion * 100).toFixed(1)}%</strong></td>
            <td class="right num">${l.avg_yellows.toFixed(2)}</td>
            <td class="right num">${(l.btts_share * 100).toFixed(1)}%</td>
          </tr>
        `).join("")}
      </tbody>
    </table>
  `;

  // TAB 2: Shots vs Conversion Scatter + Discipline + Scorelines + Tactical Table
  (function renderShotsScatter() {
    const el = document.getElementById("shotsScatterChart");
    const W = 540, H = 290, m = { t: 22, r: 28, b: 42, l: 48 };
    const pw = W - m.l - m.r, ph = H - m.t - m.b;
    const minX = Math.floor(Math.min(...leagues.map(l => l.avg_shots)) - 1);
    const maxX = Math.ceil(Math.max(...leagues.map(l => l.avg_shots)) + 1);
    const minY = Math.floor(Math.min(...leagues.map(l => l.shot_conversion * 100)) - 0.6);
    const maxY = Math.ceil(Math.max(...leagues.map(l => l.shot_conversion * 100)) + 0.8);
    const xPos = v => m.l + ((v - minX) / (maxX - minX)) * pw;
    const yPos = v => m.t + (1 - (v - minY) / (maxY - minY)) * ph;

    el.innerHTML = `
      <svg viewBox="0 0 ${W} ${H}">
        ${[minY, (minY+maxY)/2, maxY].map(v => `
          <line x1="${m.l}" x2="${W - m.r}" y1="${yPos(v)}" y2="${yPos(v)}" stroke="#E2E8F0"/>
          <text x="${m.l - 8}" y="${yPos(v) + 4}" text-anchor="end" font-size="10.5" fill="#64748B">${v.toFixed(1)}%</text>
        `).join("")}
        ${[minX, (minX+maxX)/2, maxX].map(v => `
          <line x1="${xPos(v)}" x2="${xPos(v)}" y1="${m.t}" y2="${H - m.b}" stroke="#E2E8F0"/>
          <text x="${xPos(v)}" y="${H - 22}" text-anchor="middle" font-size="10.5" fill="#64748B">${v.toFixed(0)} shots</text>
        `).join("")}
        ${leagues.map((l, idx) => {
          const cx = xPos(l.avg_shots), cy = yPos(l.shot_conversion * 100);
          return `
            <g class="sc-pt" data-idx="${idx}" style="cursor:pointer">
              <circle cx="${cx.toFixed(1)}" cy="${cy.toFixed(1)}" r="${(l.avg_goals * 4.5).toFixed(1)}" fill="${LG_COLORS[l.League]}" opacity="0.9" stroke="#FFF" stroke-width="2"/>
              <text x="${cx.toFixed(1)}" y="${(cy - 16).toFixed(1)}" text-anchor="middle" font-size="11" font-weight="700" fill="#0F172A">${l.League}</text>
            </g>
          `;
        }).join("")}
        <text x="${m.l + pw/2}" y="${H - 5}" text-anchor="middle" font-size="10.5" fill="#475569">Rata-rata Total Tembakan per Laga (HS + AS)</text>
      </svg>
    `;
    el.querySelectorAll(".sc-pt").forEach(g => {
      g.addEventListener("mousemove", (evt) => {
        const l = leagues[Number(g.dataset.idx)];
        showTooltip(evt, l.League, [
          ["Tembakan / Laga", l.avg_shots.toFixed(1)],
          ["On Target / Laga", l.avg_sot.toFixed(1)],
          ["Akurasi Tembakan", `${(l.shot_accuracy * 100).toFixed(1)}%`],
          ["Konversi Gol", `${(l.shot_conversion * 100).toFixed(1)}%`],
          ["Avg Gol", l.avg_goals.toFixed(2)]
        ]);
      });
      g.addEventListener("mouseleave", hideTooltip);
    });
  })();

  (function renderDiscipline() {
    const sorted = leagues.slice().sort((a, b) => b.avg_yellows - a.avg_yellows);
    const maxY = Math.max(...sorted.map(l => l.avg_yellows));
    document.getElementById("disciplineChart").innerHTML = sorted.map(l => `
      <div class="funnel-row">
        <div class="funnel-head">
          <span>${l.League}</span>
          <span class="num">${l.avg_yellows.toFixed(2)} Kartu Kuning · ${l.avg_fouls.toFixed(1)} Foul · ${(l.ht_comeback_win_rate*100).toFixed(1)}% Comeback</span>
        </div>
        <div class="funnel-track"><div class="funnel-fill" style="width:${((l.avg_yellows/maxY)*100).toFixed(1)}%;background:${LG_COLORS[l.League]}"></div></div>
      </div>
    `).join("");
  })();

  (function renderScorelines() {
    const el = document.getElementById("scorelineChart");
    const W = 540, H = 280, m = { t: 8, r: 80, b: 12, l: 48 };
    const pw = W - m.l - m.r, rowH = (H - m.t - m.b) / scorelines.length;
    const maxS = Math.max(...scorelines.map(s => s.share));
    el.innerHTML = `<svg viewBox="0 0 ${W} ${H}">${scorelines.map((s, i) => {
      const y = m.t + i * rowH, bw = (s.share / maxS) * pw;
      return `<g class="scr-row" data-idx="${i}" style="cursor:pointer">
        <text x="${m.l - 10}" y="${y + rowH * 0.66}" text-anchor="end" font-size="11.5" font-weight="700" fill="#0F172A">${s.scoreline}</text>
        <rect x="${m.l}" y="${y + 3}" width="${bw.toFixed(1)}" height="${rowH - 7}" rx="5" fill="${i === 0 ? "#0D9488" : "#1E293B"}" opacity="${i < 3 ? 0.95 : 0.78}"/>
        <text x="${m.l + bw + 8}" y="${y + rowH * 0.66}" font-size="11" font-weight="600" fill="#334155">${(s.share*100).toFixed(1)}% (${s.matches})</text>
      </g>`;
    }).join("")}</svg>`;
    el.querySelectorAll(".scr-row").forEach(g => {
      g.addEventListener("mousemove", (evt) => {
        const s = scorelines[Number(g.dataset.idx)];
        showTooltip(evt, `Skor ${s.scoreline}`, [["Jumlah Laga", s.matches.toLocaleString("id-ID")], ["Proporsi", `${(s.share*100).toFixed(2)}%`]]);
      });
      g.addEventListener("mouseleave", hideTooltip);
    });
  })();

  document.getElementById("tacticalTableWrap").innerHTML = `
    <table>
      <thead><tr><th>Liga</th><th class="right">Corners</th><th class="right">Kartu Merah</th><th class="right">Gol Babak 2</th><th class="right">HT Comeback Win</th><th class="right">HT Salvage Pts</th></tr></thead>
      <tbody>${leagues.map(l => `
        <tr class="data-row">
          <td><strong>${l.League}</strong></td>
          <td class="right num">${l.avg_corners.toFixed(1)}</td>
          <td class="right num">${l.avg_reds.toFixed(2)}</td>
          <td class="right num">${(l.second_half_goal_share*100).toFixed(1)}%</td>
          <td class="right num"><strong>${(l.ht_comeback_win_rate*100).toFixed(1)}%</strong></td>
          <td class="right num">${(l.ht_salvage_rate*100).toFixed(1)}%</td>
        </tr>
      `).join("")}</tbody>
    </table>
  `;

  // TAB 3: Clubs Explorer + Fortress + 25 Champions
  let clubSortCol = "ppg", clubSortAsc = false, clubLg = "ALL", clubQ = "";
  const clfEl = document.getElementById("clubLeagueFilter");
  clfEl.innerHTML = ["ALL", ...lgNames].map((lg, i) =>
    `<button class="pill-filter ${i === 0 ? "active" : ""}" data-lg="${lg}">${lg === "ALL" ? "Semua" : lg.split(" ")[0]}</button>`
  ).join("");
  clfEl.querySelectorAll(".pill-filter").forEach(b => b.addEventListener("click", () => {
    clfEl.querySelectorAll(".pill-filter").forEach(x => x.classList.remove("active"));
    b.classList.add("active"); clubLg = b.dataset.lg; renderClubTable();
  }));
  document.getElementById("clubSearch").addEventListener("input", e => { clubQ = e.target.value.trim().toLowerCase(); renderClubTable(); });
  document.querySelectorAll("#clubTable thead th").forEach(th => th.addEventListener("click", () => {
    const col = th.dataset.col;
    if (clubSortCol === col) clubSortAsc = !clubSortAsc;
    else { clubSortCol = col; clubSortAsc = ["club", "League"].includes(col); }
    renderClubTable();
  }));
  function renderClubTable() {
    const rows = clubs
      .filter(c => (clubLg === "ALL" || c.League === clubLg) && c.club.toLowerCase().includes(clubQ))
      .sort((a, b) => {
        const va = a[clubSortCol], vb = b[clubSortCol];
        return typeof va === "string" ? (clubSortAsc ? va.localeCompare(vb) : vb.localeCompare(va)) : (clubSortAsc ? va - vb : vb - va);
      });
    document.getElementById("clubTableBody").innerHTML = rows.map(c => `
      <tr class="data-row">
        <td><strong>${c.club}</strong></td>
        <td><span class="league-badge" style="background:${LG_COLORS[c.League]}">${c.League.split(" ")[0]}</span></td>
        <td class="right num">${c.seasons}</td>
        <td class="right num">${c.points}</td>
        <td class="right num"><strong>${c.ppg.toFixed(2)}</strong></td>
        <td class="right num" style="color:${c.goal_diff >= 0 ? "#0D9488" : "#E11D48"}">${c.goal_diff >= 0 ? "+" : ""}${c.goal_diff}</td>
        <td class="right num">${(c.shot_conversion * 100).toFixed(1)}%</td>
        <td class="right num"><strong>${c.home_advantage_ppg_delta >= 0 ? "+" : ""}${c.home_advantage_ppg_delta.toFixed(2)}</strong></td>
      </tr>
    `).join("");
  }
  renderClubTable();

  (function renderFortress() {
    const list = clubs.filter(c => c.seasons === 5).sort((a, b) => b.home_advantage_ppg_delta - a.home_advantage_ppg_delta).slice(0, 12);
    const el = document.getElementById("fortressChart");
    const W = 500, H = 435, m = { t: 14, r: 54, b: 28, l: 118 };
    const pw = W - m.l - m.r, rowH = (H - m.t - m.b) / list.length;
    const minX = 0.4, maxX = 2.65;
    const xPos = v => m.l + ((v - minX) / (maxX - minX)) * pw;
    el.innerHTML = `<svg viewBox="0 0 ${W} ${H}">
      ${[0.6, 1.1, 1.6, 2.1, 2.6].map(v => `<line x1="${xPos(v)}" x2="${xPos(v)}" y1="${m.t}" y2="${H - m.b}" stroke="#E2E8F0"/><text x="${xPos(v)}" y="${H - 8}" text-anchor="middle" font-size="10" fill="#64748B">${v.toFixed(1)}</text>`).join("")}
      ${list.map((c, i) => {
        const y = m.t + (i + 0.5) * rowH;
        return `<g class="fort-row" data-idx="${i}" style="cursor:pointer">
          <text x="${m.l - 10}" y="${y + 4}" text-anchor="end" font-size="11" font-weight="600" fill="#0F172A">${c.club}</text>
          <line x1="${xPos(c.away_ppg)}" x2="${xPos(c.home_ppg)}" y1="${y}" y2="${y}" stroke="#CBD5E1" stroke-width="3"/>
          <circle cx="${xPos(c.away_ppg)}" cy="${y}" r="5.5" fill="#E11D48"/>
          <circle cx="${xPos(c.home_ppg)}" cy="${y}" r="5.5" fill="#0D9488"/>
          <text x="${xPos(c.home_ppg) + 9}" y="${y + 4}" font-size="10.5" font-weight="700" fill="#0F172A">+${c.home_advantage_ppg_delta.toFixed(2)}</text>
        </g>`;
      }).join("")}
    </svg>`;
    el.querySelectorAll(".fort-row").forEach(g => {
      g.addEventListener("mousemove", (evt) => {
        const c = list[Number(g.dataset.idx)];
        showTooltip(evt, `${c.club} (${c.League})`, [
          ["Home PPG", c.home_ppg.toFixed(2)], ["Away PPG", c.away_ppg.toFixed(2)], ["Selisih Δ", `+${c.home_advantage_ppg_delta.toFixed(2)} PPG`]
        ]);
      });
      g.addEventListener("mouseleave", hideTooltip);
    });
  })();

  document.getElementById("championsTableWrap").innerHTML = `
    <table>
      <thead><tr><th>Musim</th><th>Liga</th><th>Pemuncak On-Pitch</th><th class="right">Poin</th><th class="right">PPG</th><th class="right">GD</th><th>Runner-Up</th><th class="right">Margin</th></tr></thead>
      <tbody>${champions.slice().reverse().map(c => `
        <tr class="data-row">
          <td><strong>${c.Season}</strong></td>
          <td><span class="league-badge" style="background:${LG_COLORS[c.League]}">${c.League}</span></td>
          <td><strong>${c.leader_on_pitch}</strong></td>
          <td class="right num"><strong>${c.leader_points}</strong></td>
          <td class="right num">${c.leader_ppg.toFixed(2)}</td>
          <td class="right num">+${c.leader_gd}</td>
          <td>${c.runner_up} (${c.runner_up_points})</td>
          <td class="right num">+${c.title_margin}</td>
        </tr>
      `).join("")}</tbody>
    </table>
  `;

  // TAB 4: Funnel & Storage Benchmark
  const fSteps = [
    { label: "1. Input Kotor (Simulasi 5 Anomali)", val: cleaning.dirty_rows, col: "#E11D48" },
    { label: "2. Setelah Trim & Deduplikasi", val: cleaning.after_trim_and_dedup_rows, col: "#D97706" },
    { label: "3. Setelah Multi-Format Date Parse", val: cleaning.after_date_validation_rows, col: "#0284C7" },
    { label: "4. Setelah Filter NULL Skor & Tembakan", val: cleaning.after_null_filter_rows, col: "#334155" },
    { label: "5. Silver Bersih (Filter Outlier Negatif)", val: cleaning.final_clean_rows, col: "#0D9488" }
  ];
  document.getElementById("funnelContainer").innerHTML = fSteps.map(s => {
    const pct = (s.val / cleaning.dirty_rows) * 100;
    return `<div class="funnel-row"><div class="funnel-head"><span>${s.label}</span><span class="num">${s.val.toLocaleString("id-ID")} (${pct.toFixed(1)}%)</span></div>
      <div class="funnel-track"><div class="funnel-fill" style="width:${pct.toFixed(1)}%;background:${s.col}"></div></div></div>`;
  }).join("");
  document.getElementById("cleaningSummaryNote").innerHTML =
    `PySpark membuang <strong>${cleaning.total_removed_rows} baris bermasalah</strong> (${cleaning.injected_duplicates} duplikat, ${cleaning.injected_invalid_dates} tanggal invalid, ${cleaning.injected_null_rows} NULL, ${cleaning.injected_negative_outliers} outlier negatif) dan merapikan ${cleaning.injected_whitespace_rows} spasi klub → <strong>0 NULL &amp; 0 outlier negatif</strong>.`;

  function renderBench(mode = "scaled") {
    const data = benchmark[mode];
    const maxS = Math.max(...data.map(d => d.size_MB));
    const maxL = Math.max(...data.flatMap(d => [d.median_query_seconds, d.filtered_query_seconds]));
    const cols = { "CSV": "#E11D48", "Parquet": "#0D9488", "Parquet (League/Season)": "#0F172A" };
    document.getElementById("benchSizeChart").innerHTML =
      `<div style="font-size:12px;font-weight:700;color:#334155;margin-bottom:8px">Ukuran Storage (MB) — ${mode === "scaled" ? `${benchmark.scaled_rows.toLocaleString("id-ID")} baris × ${benchmark.columns_benchmarked} kolom (${benchmark.scale_factor}×)` : `${benchmark.real_rows.toLocaleString("id-ID")} baris × ${benchmark.columns_benchmarked} kolom`}</div>` +
      data.map(d => `<div class="funnel-row"><div class="funnel-head"><span>${d.format}</span><span class="num">${d.size_MB.toFixed(3)} MB ${d.size_reduction_vs_csv_pct > 0 ? `(-${d.size_reduction_vs_csv_pct.toFixed(1)}%)` : "(Baseline)"}</span></div>
        <div class="funnel-track"><div class="funnel-fill" style="width:${Math.max(3,(d.size_MB/maxS)*100).toFixed(1)}%;background:${cols[d.format]}"></div></div></div>`).join("");

    document.getElementById("benchLatencyChart").innerHTML =
      `<div style="font-size:12px;font-weight:700;color:#334155;margin-bottom:8px">Median Latensi Query (detik · ${benchmark.benchmark_repeats}× Run)</div>` +
      data.map(d => `<div style="margin-bottom:10px"><div style="font-size:12px;font-weight:600;margin-bottom:4px">${d.format}</div>
        <div style="display:grid;gap:4px">
          <div style="display:flex;align-items:center;gap:8px;font-size:11.5px"><span style="width:125px;color:#64748B">Full Multi-League</span><div class="funnel-track" style="flex:1;height:8px"><div class="funnel-fill" style="width:${((d.median_query_seconds/maxL)*100).toFixed(1)}%;background:#0F172A"></div></div><span class="num" style="width:52px;text-align:right;font-weight:700">${d.median_query_seconds.toFixed(3)}s</span></div>
          <div style="display:flex;align-items:center;gap:8px;font-size:11.5px"><span style="width:125px;color:#64748B">EPL 25/26 Pruning</span><div class="funnel-track" style="flex:1;height:8px"><div class="funnel-fill" style="width:${((d.filtered_query_seconds/maxL)*100).toFixed(1)}%;background:#0D9488"></div></div><span class="num" style="width:52px;text-align:right;font-weight:700">${d.filtered_query_seconds.toFixed(3)}s</span></div>
        </div></div>`).join("");
  }
  document.querySelectorAll("#benchDatasetToggle .pill-filter").forEach(b => b.addEventListener("click", () => {
    document.querySelectorAll("#benchDatasetToggle .pill-filter").forEach(x => x.classList.remove("active"));
    b.classList.add("active"); renderBench(b.dataset.ds);
  }));
  renderBench("scaled");

  document.getElementById("benchTableWrap").innerHTML = `
    <table>
      <thead><tr><th>Dataset</th><th>Format</th><th class="right">Ukuran (MB)</th><th class="right">Hemat Size</th><th class="right">Full Agg (s)</th><th class="right">Partition Pruning (s)</th><th class="right">Pruning Speedup</th></tr></thead>
      <tbody>${["real", "scaled"].flatMap(kind => benchmark[kind].map(r => `
        <tr class="data-row">
          <td>${kind === "real" ? `Riil (${benchmark.real_rows.toLocaleString("id-ID")} baris)` : `Skala ${benchmark.scale_factor}× (${benchmark.scaled_rows.toLocaleString("id-ID")} baris)`}</td>
          <td><strong>${r.format}</strong></td>
          <td class="right num">${r.size_MB.toFixed(4)}</td>
          <td class="right num" style="color:${r.size_reduction_vs_csv_pct > 0 ? "#0D9488" : "#64748B"}">${r.size_reduction_vs_csv_pct > 0 ? `-${r.size_reduction_vs_csv_pct.toFixed(1)}%` : "Baseline"}</td>
          <td class="right num">${r.median_query_seconds.toFixed(3)} s</td>
          <td class="right num">${r.filtered_query_seconds.toFixed(3)} s</td>
          <td class="right num" style="color:${r.filter_speedup_vs_csv_pct > 0 ? "#0D9488" : "#64748B"}">${r.filter_speedup_vs_csv_pct > 0 ? `+${r.filter_speedup_vs_csv_pct.toFixed(1)}%` : "Baseline"}</td>
        </tr>
      `)).join("")}</tbody>
    </table>
  `;

  requestAnimationFrame(() => positionPill(tabBtns[0], true));
})();
</script>
</body>
</html>
"""


def build_interactive_dashboard(metrics: dict[str, Any], paths: ProjectPaths) -> Path:
    """Render self-contained interactive HTML executive dashboard into outputs/."""
    paths.ensure_directories()
    payload = json.dumps(metrics, ensure_ascii=False).replace("</", "<\\/")
    html = DASHBOARD_TEMPLATE.replace("__METRICS_JSON__", payload)
    out_path = paths.outputs_dir / "EPL_Analytics_Dashboard.html"
    out_path.write_text(html, encoding="utf-8")
    (paths.data_dir / "home_advantage_trends.html").write_text(html, encoding="utf-8")
    return out_path
