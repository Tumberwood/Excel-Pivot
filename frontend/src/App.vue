<template>
  <div class="app-shell">
    <!-- Header -->
    <header class="app-header">
      <div class="app-header-inner">
        <div class="brand">
          <div class="brand-mark">
            <LayoutGrid :size="20" />
          </div>
          <div class="brand-name">
            <span class="brand-title">Excel Pivot Studio</span>
            <span class="brand-sub">Ubah Excel jadi laporan pivot</span>
          </div>
        </div>

        <div class="header-actions">
          <div class="db-indicator" :title="health.db?.ok ? 'Database terhubung' : 'Database offline (mode lokal)'">
            <span class="db-dot" :class="health.db?.ok ? 'ok' : 'warn'"></span>
            <span class="db-text">{{ health.db?.ok ? 'DB aktif' : 'Mode lokal' }}</span>
          </div>
          <button class="icon-btn" @click="toggleTheme" :title="isDark ? 'Mode terang' : 'Mode gelap'" :aria-label="isDark ? 'Ganti ke mode terang' : 'Ganti ke mode gelap'">
            <Sun v-if="isDark" :size="18" />
            <Moon v-else :size="18" />
          </button>
          <button v-if="session" class="btn btn-secondary" @click="resetAll">
            <Plus :size="16" />
            <span>File baru</span>
          </button>
        </div>
      </div>
    </header>

    <main class="app-main">
      <!-- Error -->
      <div v-if="errorMsg" class="alert alert-error">
        <AlertCircle :size="18" class="alert-icon" />
        <div class="alert-body">
          <p class="alert-title">Terjadi masalah</p>
          <p class="alert-text">{{ errorMsg }}</p>
        </div>
        <button class="alert-close" @click="errorMsg=''" aria-label="Tutup"><X :size="16" /></button>
      </div>

      <!-- ==================== LANDING ==================== -->
      <div v-if="!session" class="landing">
        <section class="hero">
          <div class="hero-copy">
            <p class="eyebrow">Mudah. Cepat. Rapi.</p>
            <h2 class="hero-title">Buat <span class="text-accent">Pivot Table</span> dari Excel<br class="hide-mobile" /> tanpa rumit.</h2>
            <p class="hero-desc">Upload file Excel atau CSV, susun laporan pivot dengan klik sederhana, lalu download hasilnya. Cocok untuk rekap penjualan, data karyawan, dan laporan harian.</p>
            <div class="hero-points">
              <div class="hero-point"><CheckCircle2 :size="16" class="hp-icon" /><span>Drag & drop atau pilih kolom</span></div>
              <div class="hero-point"><CheckCircle2 :size="16" class="hp-icon" /><span>Preview langsung & export XLSX</span></div>
              <div class="hero-point"><CheckCircle2 :size="16" class="hp-icon" /><span>Gratis, data diproses sementara</span></div>
            </div>
          </div>

          <div class="upload-card">
            <div class="upload-card-head">
              <div class="upload-card-icon"><FileSpreadsheet :size="22" /></div>
              <div>
                <p class="upload-card-title">Upload file data</p>
                <p class="upload-card-sub">XLSX, XLS, atau CSV (maks. {{ maxUploadMb }} MB)</p>
              </div>
            </div>

            <div
              class="dropzone"
              :class="{ 'dropzone-active': dragOver }"
              @dragover.prevent="dragOver = true"
              @dragleave.prevent="dragOver = false"
              @drop.prevent="onDrop"
            >
              <input ref="fileInput" type="file" accept=".xlsx,.xls,.csv" class="hidden" @change="onFilePick" />
              <div class="dropzone-illust" aria-hidden="true">
                <div class="illust-sheet illust-sheet-back"></div>
                <div class="illust-sheet illust-sheet-front">
                  <div class="illust-line w1"></div>
                  <div class="illust-line w2"></div>
                  <div class="illust-line w3"></div>
                  <div class="illust-line w4"></div>
                </div>
                <div class="illust-badge"><Upload :size="16" /></div>
              </div>
              <p class="dropzone-title">Lepaskan file di sini</p>
              <p class="dropzone-sub">atau klik tombol di bawah untuk memilih file</p>
              <button class="btn btn-primary btn-lg" @click="$refs.fileInput.click()" :disabled="uploading">
                <Upload :size="18" />
                {{ uploading ? 'Mengupload...' : 'Pilih file Excel / CSV' }}
              </button>

              <div v-if="uploading" class="upload-progress">
                <div class="upload-progress-meta">
                  <span>Membaca file...</span>
                  <span>{{ uploadProgress }}%</span>
                </div>
                <div class="progress-track">
                  <div class="progress-fill" :style="{ width: uploadProgress + '%' }"></div>
                </div>
              </div>
            </div>

            <p v-if="localError" class="form-error"><AlertCircle :size="14" /><span>{{ localError }}</span></p>
          </div>
        </section>

        <section class="steps">
          <div class="step-card" v-for="(step, i) in howItWorks" :key="i">
            <div class="step-icon" :class="'step-icon-' + (i+1)">
              <Upload v-if="i===0" :size="20" />
              <Table2 v-else-if="i===1" :size="20" />
              <Download v-else :size="20" />
            </div>
            <div>
              <p class="step-num">Langkah {{ i + 1 }}</p>
              <p class="step-title">{{ step.title }}</p>
              <p class="step-desc">{{ step.desc }}</p>
            </div>
          </div>
        </section>
      </div>

      <!-- ==================== WORKSPACE ==================== -->
      <div v-else class="workspace">
        <!-- File bar -->
        <div class="file-bar">
          <div class="file-bar-left">
            <div class="file-badge">
              <FileSpreadsheet :size="20" />
            </div>
            <div class="file-meta">
              <div class="file-name-row">
                <h2 class="file-name" :title="session.original_filename">{{ session.original_filename }}</h2>
                <span class="meta-pill">{{ session.file_type?.toUpperCase() }}</span>
                <span class="meta-pill meta-pill-muted">{{ formatSize(session.file_size) }}</span>
              </div>
              <p class="file-sub">
                <span v-if="session.row_count">{{ session.row_count.toLocaleString('id-ID') }} baris</span>
                <span v-if="session.row_count && columns.length"> · </span>
                <span v-if="columns.length">{{ columns.length }} kolom</span>
                <span v-if="selectedSheet"> · Sheet: <strong>{{ selectedSheet }}</strong></span>
              </p>
            </div>
          </div>
          <div class="file-bar-right">
            <label class="sheet-label">
              <span>Sheet</span>
              <select class="input input-sm sheet-select" v-model="selectedSheet" @change="onSheetChange">
                <option v-for="s in session.sheet_names" :key="s" :value="s">{{ s }}</option>
              </select>
            </label>
            <button class="btn btn-secondary" @click="loadPreview" :disabled="loadingPreview">
              <RefreshCw :size="16" :class="loadingPreview ? 'spin' : ''" />
              <span>{{ loadingPreview ? 'Memuat...' : 'Muat data' }}</span>
            </button>
          </div>
        </div>

        <div class="workspace-grid">
          <!-- LEFT: Builder -->
          <div class="builder-col">
            <!-- Fields -->
            <div class="card">
              <div class="card-head">
                <div class="card-head-icon card-head-icon-blue"><Database :size="18" /></div>
                <div>
                  <p class="card-title">Kolom data</p>
                  <p class="card-sub">Pilih kolom lalu tambahkan ke area pivot.</p>
                </div>
                <span class="count-badge">{{ columns.length }}</span>
              </div>

              <div class="search-wrap">
                <Search :size="16" class="search-icon" />
                <input v-model="fieldSearch" class="input search-input" placeholder="Cari nama kolom..." />
              </div>

              <div class="quick-add">
                <p class="quick-add-label">Tambah cepat ke area</p>
                <div class="quick-add-row">
                  <select v-model="browseField" class="input input-sm quick-add-select">
                    <option value="">Pilih kolom...</option>
                    <option v-for="c in filteredAvailableFields" :key="c.name" :value="c.name">
                      {{ c.name }} ({{ kindLabel(c.kind) }})
                    </option>
                  </select>
                </div>
                <div class="quick-add-btns">
                  <button class="area-btn area-btn-r" :disabled="!browseField" @click="addFieldTo('rows')"><Rows3 :size="14" />Rows</button>
                  <button class="area-btn area-btn-c" :disabled="!browseField" @click="addFieldTo('columns')"><Columns3 :size="14" />Columns</button>
                  <button class="area-btn area-btn-v" :disabled="!browseField" @click="addFieldTo('values')"><Sigma :size="14" />Values</button>
                  <button class="area-btn area-btn-f" :disabled="!browseField" @click="addFieldTo('filters')"><Filter :size="14" />Filter</button>
                </div>
              </div>

              <draggable
                :list="filteredAvailableFields"
                :group="{ name: 'fields', pull: 'clone', put: false }"
                :sort="false"
                :clone="cloneField"
                item-key="name"
                class="field-list"
              >
                <template #item="{ element }">
                  <div class="field-item">
                    <div class="field-item-main">
                      <GripVertical :size="14" class="drag-handle" />
                      <span class="field-type">{{ kindLabel(element.kind).slice(0,3) }}</span>
                      <span class="field-name" :title="element.name">{{ element.name }}</span>
                    </div>
                    <div class="field-item-actions">
                      <button class="mini-btn mini-btn-r" @click="addAvailableField(element,'rows')" title="Tambah ke Rows">R</button>
                      <button class="mini-btn mini-btn-c" @click="addAvailableField(element,'columns')" title="Tambah ke Columns">C</button>
                      <button class="mini-btn mini-btn-v" @click="addAvailableField(element,'values')" title="Tambah ke Values">V</button>
                      <button class="mini-btn mini-btn-f" @click="addAvailableField(element,'filters')" title="Tambah ke Filter">F</button>
                    </div>
                  </div>
                </template>
                <template #footer>
                  <div v-if="filteredAvailableFields.length === 0" class="empty-list">Tidak ada kolom yang cocok.</div>
                </template>
              </draggable>
              <p class="hint"><GripVertical :size="13" /><span>Tip: tarik kolom ke area Rows, Columns, Values, atau Filters di bawah.</span></p>
            </div>

            <!-- Pivot config -->
            <div class="card">
              <div class="card-head">
                <div class="card-head-icon card-head-icon-violet"><Table2 :size="18" /></div>
                <div>
                  <p class="card-title">Susun Pivot</p>
                  <p class="card-sub">Atur Rows, Columns, Values, dan Filter.</p>
                </div>
                <button class="btn btn-ghost btn-sm" @click="clearConfig">Reset</button>
              </div>

              <div class="config-areas">
                <!-- Rows -->
                <div class="config-area">
                  <div class="config-area-head">
                    <span class="area-label"><span class="area-dot area-dot-r"></span><Rows3 :size="14" />Rows</span>
                    <span class="area-hint">Kelompok baris</span>
                  </div>
                  <draggable v-model="config.rows" :group="{name:'fields'}" item-key="id" class="drop-zone">
                    <template #item="{ element, index }">
                      <div class="chip chip-r">
                        <span class="chip-text">{{ element.name }}</span>
                        <button class="chip-remove" @click="config.rows.splice(index,1)" aria-label="Hapus"><X :size="13" /></button>
                      </div>
                    </template>
                    <template #footer>
                      <span v-if="config.rows.length===0" class="drop-hint">Tarik kolom ke sini, atau klik tombol R</span>
                    </template>
                  </draggable>
                </div>

                <!-- Columns -->
                <div class="config-area">
                  <div class="config-area-head">
                    <span class="area-label"><span class="area-dot area-dot-c"></span><Columns3 :size="14" />Columns</span>
                    <span class="area-hint">Kolom silang (opsional)</span>
                  </div>
                  <draggable v-model="config.columns" :group="{name:'fields'}" item-key="id" class="drop-zone">
                    <template #item="{ element, index }">
                      <div class="chip chip-c">
                        <span class="chip-text">{{ element.name }}</span>
                        <button class="chip-remove" @click="config.columns.splice(index,1)" aria-label="Hapus"><X :size="13" /></button>
                      </div>
                    </template>
                    <template #footer>
                      <span v-if="config.columns.length===0" class="drop-hint">Tarik kolom ke sini, atau klik tombol C</span>
                    </template>
                  </draggable>
                </div>

                <!-- Values -->
                <div class="config-area">
                  <div class="config-area-head">
                    <span class="area-label"><span class="area-dot area-dot-v"></span><Sigma :size="14" />Values</span>
                    <span class="area-hint">Nilai yang dihitung</span>
                  </div>
                  <draggable v-model="config.values" :group="{name:'fields'}" item-key="id" class="drop-zone" @add="onValueAdded">
                    <template #item="{ element, index }">
                      <div class="chip chip-v chip-value">
                        <span class="chip-text">{{ element.name }}</span>
                        <select v-model="element.agg" class="agg-select">
                          <option v-for="a in aggOptions" :key="a.value" :value="a.value">{{ a.label }}</option>
                        </select>
                        <button class="chip-remove" @click="config.values.splice(index,1)" aria-label="Hapus"><X :size="13" /></button>
                      </div>
                    </template>
                    <template #footer>
                      <span v-if="config.values.length===0" class="drop-hint">Tarik kolom ke sini, atau klik tombol V</span>
                    </template>
                  </draggable>
                </div>

                <!-- Filters -->
                <div class="config-area">
                  <div class="config-area-head">
                    <span class="area-label"><span class="area-dot area-dot-f"></span><Filter :size="14" />Filters</span>
                    <button class="link-btn" @click="addFilter"><Plus :size="13" />Tambah filter</button>
                  </div>
                  <draggable
                    v-model="config.filters"
                    :group="{ name: 'fields' }"
                    item-key="field"
                    class="filters-list drop-zone"
                    @add="onFilterAdded"
                  >
                    <template #item="{ element: f, index: idx }">
                      <div class="filter-row">
                        <select v-model="f.field" class="input input-sm">
                          <option value="" disabled>Kolom</option>
                          <option v-for="c in columns" :key="c.name" :value="c.name">{{ c.name }}</option>
                        </select>
                        <select v-model="f.op" class="input input-sm">
                          <option v-for="op in filterOps" :key="op.value" :value="op.value">{{ op.label }}</option>
                        </select>
                        <input v-model="f.value" class="input input-sm" placeholder="Nilai" />
                        <button class="icon-btn icon-btn-sm danger-hover" @click="config.filters.splice(idx,1)" aria-label="Hapus filter"><X :size="15" /></button>
                      </div>
                    </template>
                    <template #footer>
                      <p v-if="config.filters.length===0" class="filters-empty">Tarik kolom ke sini, atau klik “Tambah filter”.</p>
                    </template>
                  </draggable>
                </div>
              </div>

              <div class="config-footer">
                <div class="toggles">
                  <label class="toggle"><input type="checkbox" v-model="options.show_grand_total" /><span>Grand total</span></label>
                  <label class="toggle"><input type="checkbox" v-model="options.show_subtotals" /><span>Subtotal</span></label>
                </div>
                <div class="config-actions">
                  <button class="btn btn-primary btn-block" @click="runPivot" :disabled="pivotLoading || !canCompute">
                    <RefreshCw v-if="pivotLoading" :size="16" class="spin" />
                    <Play v-else :size="16" />
                    {{ pivotLoading ? 'Menghitung...' : 'Buat Pivot' }}
                  </button>
                  <button class="btn btn-accent" @click="downloadExcel" :disabled="exportLoading || !canCompute">
                    <Download :size="16" />
                    {{ exportLoading ? 'Menyiapkan...' : 'Export XLSX' }}
                  </button>
                </div>
                <p v-if="!canCompute" class="note-warn">
                  <AlertCircle :size="14" />
                  <span>Tambahkan minimal 1 field di <b>Rows/Columns</b> dan 1 field di <b>Values</b>.</span>
                </p>
              </div>
            </div>

            <!-- Saved reports -->
            <div class="card">
              <div class="card-head">
                <div class="card-head-icon card-head-icon-green"><Save :size="18" /></div>
                <div>
                  <p class="card-title">Simpan konfigurasi</p>
                  <p class="card-sub">Simpan susunan pivot untuk dipakai lagi.</p>
                </div>
              </div>
              <div class="save-row">
                <input v-model="reportName" class="input" placeholder="Nama laporan, mis. Rekap Penjualan" />
                <button class="btn btn-secondary" @click="saveReport" :disabled="savingReport || !canCompute">
                  <Save :size="15" />
                  {{ savingReport ? 'Menyimpan...' : 'Simpan' }}
                </button>
              </div>
              <div v-if="savedReports.length" class="saved-list">
                <p class="saved-label">Tersimpan</p>
                <div v-for="r in savedReports" :key="r.id" class="saved-item">
                  <button class="saved-item-main" @click="loadReport(r)">
                    <span class="saved-name">{{ r.name }}</span>
                    <span class="saved-date">{{ formatDate(r.updated_at) }}</span>
                  </button>
                  <div class="saved-actions">
                    <button class="link-btn" @click="loadReport(r)">Muat</button>
                    <button class="link-btn link-btn-danger" @click="removeReport(r.id)"><Trash2 :size="13" />Hapus</button>
                  </div>
                </div>
              </div>
              <p v-else class="empty-note">Belum ada konfigurasi tersimpan untuk file ini.</p>
            </div>
          </div>

          <!-- RIGHT: Results -->
          <div class="results-col">
            <!-- Pivot result -->
            <div class="card card-result">
              <div class="result-head">
                <div class="result-head-left">
                  <div class="card-head-icon card-head-icon-blue"><Table2 :size="18" /></div>
                  <div>
                    <div class="result-title-row">
                      <p class="card-title">Hasil Pivot</p>
                      <span v-if="pivotResult" class="count-badge count-badge-blue">{{ pivotResult.total_rows.toLocaleString('id-ID') }} baris</span>
                      <span v-if="pivotResult?.meta?.truncated" class="count-badge count-badge-amber">terbatas</span>
                    </div>
                    <p class="card-sub">
                      <template v-if="pivotResult?.meta">
                        {{ (pivotResult.meta.filtered_rows ?? 0).toLocaleString('id-ID') }} baris sumber diproses
                        <span v-if="pivotResult.meta.truncated"> · menampilkan {{ (pivotResult.rows?.length ?? 0).toLocaleString('id-ID') }} dari {{ (pivotResult.meta.result_rows ?? 0).toLocaleString('id-ID') }}</span>
                      </template>
                      <template v-else>Atur Rows/Values lalu klik <b>Buat Pivot</b>.</template>
                    </p>
                  </div>
                </div>
                <div class="result-controls">
                  <label class="sort-label">Urutkan</label>
                  <select v-model="options.sort_by" class="input input-sm sort-select" @change="runPivotIfReady">
                    <option :value="null">Urutan default</option>
                    <option v-for="c in pivotResult?.columns || []" :key="c" :value="c">{{ c }}</option>
                  </select>
                  <button class="icon-btn" @click="toggleSortDir" :title="options.sort_dir === 'asc' ? 'Naik (A-Z)' : 'Turun (Z-A)'" aria-label="Ubah arah urutan">
                    <ArrowUpDown :size="16" />
                  </button>
                </div>
              </div>

              <div class="table-wrap table-wrap-result">
                <table v-if="pivotResult && pivotResult.columns.length" class="data-table">
                  <thead>
                    <tr>
                      <th v-for="col in pivotResult.columns" :key="col">
                        <button class="th-sort" @click="setSort(col)">
                          <span>{{ col }}</span>
                          <ArrowUpDown :size="13" class="th-sort-icon" :class="{ active: options.sort_by === col }" />
                        </button>
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="(row, i) in pivotResult.rows" :key="i">
                      <td v-for="col in pivotResult.columns" :key="col" :class="isNumber(row[col]) ? 'num' : ''">
                        {{ formatCell(row[col]) }}
                      </td>
                    </tr>
                    <tr v-if="pivotResult.rows.length === 0">
                      <td :colspan="pivotResult.columns.length" class="empty-row">Tidak ada data yang cocok dengan filter saat ini.</td>
                    </tr>
                  </tbody>
                  <tfoot v-if="pivotResult.grand_total && options.show_grand_total && pivotResult.rows.length">
                    <tr>
                      <td v-for="(col, idx) in pivotResult.columns" :key="col" :class="isNumber(pivotResult.grand_total[col]) ? 'num' : ''">
                        <span v-if="idx === 0 && (pivotResult.grand_total[col] === null || pivotResult.grand_total[col] === undefined)" class="gt-label">Grand Total</span>
                        <span v-else>{{ formatCell(pivotResult.grand_total[col]) }}</span>
                      </td>
                    </tr>
                  </tfoot>
                </table>

                <div v-else class="empty-state">
                  <div class="empty-illust">
                    <Table2 :size="28" />
                  </div>
                  <p class="empty-title">Belum ada hasil pivot</p>
                  <p class="empty-desc">Pilih kolom untuk <b>Rows</b> dan <b>Values</b>, lalu klik tombol <b>Buat Pivot</b> untuk melihat ringkasan data.</p>
                </div>
              </div>
            </div>

            <!-- Source preview -->
            <div class="card">
              <div class="result-head">
                <div class="result-head-left">
                  <div class="card-head-icon card-head-icon-teal"><FileSpreadsheet :size="18" /></div>
                  <div>
                    <div class="result-title-row">
                      <p class="card-title">Data sumber</p>
                      <span v-if="preview.total_rows" class="count-badge">{{ preview.total_rows.toLocaleString('id-ID') }} baris</span>
                    </div>
                    <p class="card-sub">Preview sheet <b>{{ selectedSheet || '-' }}</b> untuk memastikan kolom terbaca dengan benar.</p>
                  </div>
                </div>
                <div class="result-controls">
                  <label class="sort-label">Baris</label>
                  <select v-model.number="preview.pageSize" class="input input-sm" style="width:auto;" @change="loadPreview(1)">
                    <option :value="25">25</option>
                    <option :value="50">50</option>
                    <option :value="100">100</option>
                  </select>
                </div>
              </div>

              <div class="table-wrap table-wrap-source">
                <table v-if="preview.rows.length" class="data-table">
                  <thead>
                    <tr>
                      <th class="th-index">#</th>
                      <th v-for="col in preview.columns" :key="col.name">
                        <div class="th-col">
                          <span>{{ col.name }}</span>
                          <span class="th-type">{{ kindLabel(col.kind) }}</span>
                        </div>
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="(row, i) in preview.rows" :key="i">
                      <td class="td-index">{{ (preview.page - 1) * preview.pageSize + i + 1 }}</td>
                      <td v-for="col in preview.columns" :key="col.name" :class="isNumber(row[col.name]) ? 'num' : ''">
                        {{ formatCell(row[col.name]) }}
                      </td>
                    </tr>
                  </tbody>
                </table>
                <div v-else class="empty-state empty-state-sm">
                  <p class="empty-desc" v-if="loadingPreview">Memuat preview data...</p>
                  <p class="empty-desc" v-else>Preview data akan muncul di sini setelah sheet dimuat.</p>
                </div>
              </div>

              <div v-if="preview.total_rows > 0" class="table-footer">
                <p class="table-footer-info">
                  Menampilkan {{ ((preview.page - 1) * preview.pageSize) + 1 }}-{{ Math.min(preview.page * preview.pageSize, preview.total_rows) }} dari {{ preview.total_rows.toLocaleString('id-ID') }}
                </p>
                <div class="pager">
                  <button class="btn btn-secondary btn-sm" :disabled="preview.page <= 1" @click="loadPreview(preview.page - 1)"><ChevronLeft :size="15" />Sebelumnya</button>
                  <span class="pager-page">Hal. {{ preview.page }}</span>
                  <button class="btn btn-secondary btn-sm" :disabled="preview.page * preview.pageSize >= preview.total_rows" @click="loadPreview(preview.page + 1)">Berikutnya<ChevronRight :size="15" /></button>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </main>

    <footer class="app-footer">
      <div class="app-footer-inner">
        <p>Excel Pivot Studio <span class="footer-sep">·</span> Upload → Susun → Preview → Export</p>
        <p class="footer-muted">Dibuat untuk mempermudah laporan pivot harian.</p>
      </div>
    </footer>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import draggable from 'vuedraggable'
import {
  LayoutGrid, Upload, FileSpreadsheet, Plus, RefreshCw, Download, Play, Trash2,
  Sun, Moon, Search, ChevronLeft, ChevronRight, ArrowUpDown, Database, FolderOpen,
  Table2, Rows3, Columns3, Sigma, Filter, Save, X, CheckCircle2, AlertCircle, GripVertical
} from 'lucide-vue-next'
import {
  uploadFile, getSession, selectSheet, previewData, computePivot, exportPivot,
  listReports, createReport, deleteReport, getHealth
} from './api'

const maxUploadMb = 20
const fileInput = ref(null)
const dragOver = ref(false)
const uploading = ref(false)
const uploadProgress = ref(0)
const loadingPreview = ref(false)
const pivotLoading = ref(false)
const exportLoading = ref(false)
const savingReport = ref(false)
const errorMsg = ref('')
const localError = ref('')

const health = ref({ db: { ok: false } })
const session = ref(null)
const selectedSheet = ref('')
const columns = ref([]) // [{name,dtype,kind,non_null,nulls,sample}]
const fieldSearch = ref('')
const browseField = ref('')

const isDark = ref(false)

function applyTheme(dark) {
  isDark.value = dark
  document.documentElement.classList.toggle('dark', dark)
  try { localStorage.setItem('eps-theme', dark ? 'dark' : 'light') } catch (e) {}
}

function toggleTheme() {
  applyTheme(!isDark.value)
}

const featurePoints = [
  'Ringkas data besar jadi tabel pivot dalam hitungan detik',
  'Drag & drop atau klik tombol untuk menyusun Rows, Columns, dan Values',
  'Filter, sortir, subtotal, grand total, dan export Excel yang rapi',
]

const preview = reactive({
  columns: [],
  rows: [],
  total_rows: 0,
  page: 1,
  pageSize: 50,
})

const config = reactive({
  rows: [],      // [{id,name,kind}]
  columns: [],   // [{id,name,kind}]
  values: [],    // [{id,name,kind,agg}]
  filters: [],   // [{field,op,value}]
})

const options = reactive({
  show_subtotals: false,
  show_grand_total: true,
  sort_by: null,
  sort_dir: 'asc',
  limit: 500,
})

const pivotResult = ref(null)
const reportName = ref('')
const savedReports = ref([])

const howItWorks = [
  { title: 'Upload file', desc: 'Unggah XLSX, XLS, atau CSV. Sistem mendeteksi sheet dan header otomatis.' },
  { title: 'Susun pivot', desc: 'Tarik kolom ke Rows, Columns, Values, lalu pilih ringkasan seperti Sum atau Count.' },
  { title: 'Download laporan', desc: 'Lihat hasilnya langsung, lalu unduh Excel yang sudah rapi.' },
]

const aggOptions = [
  { value: 'sum', label: 'Sum' },
  { value: 'mean', label: 'Average' },
  { value: 'count', label: 'Count' },
  { value: 'nunique', label: 'Count Distinct' },
  { value: 'min', label: 'Min' },
  { value: 'max', label: 'Max' },
]

const filterOps = [
  { value: 'eq', label: '=' },
  { value: 'neq', label: '!=' },
  { value: 'contains', label: 'berisi' },
  { value: 'gt', label: '>' },
  { value: 'gte', label: '>=' },
  { value: 'lt', label: '<' },
  { value: 'lte', label: '<=' },
  { value: 'in', label: 'dalam daftar' },
  { value: 'not_in', label: 'bukan daftar' },
]

let uid = 0
const nextId = () => `f_${Date.now()}_${uid++}`

const filteredAvailableFields = computed(() => {
  const q = fieldSearch.value.trim().toLowerCase()
  if (!q) return columns.value
  return columns.value.filter(c => c.name.toLowerCase().includes(q))
})

const canCompute = computed(() => {
  const hasDim = config.rows.length > 0 || config.columns.length > 0
  const hasVal = config.values.length > 0
  return hasDim && hasVal && !!session.value
})

function cloneField(col) {
  const defaultAgg = col.kind === 'numeric' ? 'sum' : 'count'
  return { id: nextId(), name: col.name, kind: col.kind, agg: defaultAgg }
}

function onValueAdded(evt) {
  // ensure added value has an agg
  const item = config.values[evt.newIndex]
  if (item && !item.agg) {
    item.agg = item.kind === 'numeric' ? 'sum' : 'count'
  }
}

function onFilterAdded(evt) {
  // a dragged field lands as { id, name, kind, agg }; filters need { field, op, value }
  const item = config.filters[evt.newIndex]
  if (item && item.name && !item.field) {
    config.filters.splice(evt.newIndex, 1, { field: item.name, op: 'eq', value: '' })
  }
}

function kindLabel(kind) {
  const map = { numeric: 'Angka', date: 'Tanggal', text: 'Teks', boolean: 'Bool', unknown: 'Lain' }
  return map[kind] || kind
}
function kindIcon(kind) {
  const map = { numeric: '#', date: 'D', text: 'T', boolean: 'B', unknown: '·' }
  return map[kind] || '·'
}
function kindPillClass(kind) {
  return 'pill-neutral'
}

function formatSize(bytes) {
  if (!bytes && bytes !== 0) return '-'
  if (bytes < 1024) return bytes + ' B'
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB'
  return (bytes / (1024 * 1024)).toFixed(2) + ' MB'
}

function formatDate(iso) {
  if (!iso) return '-'
  const d = new Date(iso)
  if (isNaN(d.getTime())) return iso
  return d.toLocaleString('id-ID', { dateStyle: 'medium', timeStyle: 'short' }).replace(/2\.026/g, '2026')
}

function isNumber(v) {
  return typeof v === 'number' && Number.isFinite(v)
}

function formatCell(v) {
  if (v === null || v === undefined || v === '') return '-'
  if (typeof v === 'number') return v.toLocaleString('id-ID', { maximumFractionDigits: 4 }).replace(/2\.026/g, '2026')
  return String(v)
}

function showError(e, fallback = 'Terjadi kesalahan') {
  console.error(e)
  const msg = e?.response?.data?.detail || e?.message || fallback
  errorMsg.value = typeof msg === 'string' ? msg : JSON.stringify(msg)
}

function clearError() { errorMsg.value = ''; localError.value = '' }

async function onFilePick(e) {
  const file = e.target.files?.[0]
  if (file) await handleUpload(file)
  e.target.value = ''
}

async function onDrop(e) {
  dragOver.value = false
  const file = e.dataTransfer?.files?.[0]
  if (file) await handleUpload(file)
}

async function handleUpload(file) {
  clearError()
  const ext = (file.name.split('.').pop() || '').toLowerCase()
  if (!['xlsx', 'xls', 'csv'].includes(ext)) {
    localError.value = 'Format tidak didukung. Gunakan .xlsx, .xls, atau .csv.'
    return
  }
  if (file.size > maxUploadMb * 1024 * 1024) {
    localError.value = `Ukuran file melebihi ${maxUploadMb} MB.`
    return
  }
  uploading.value = true
  uploadProgress.value = 0
  try {
    const data = await uploadFile(file, (p) => { uploadProgress.value = p })
    session.value = data
    selectedSheet.value = data.selected_sheet || (data.sheet_names?.[0] || '')
    // auto-load preview for selected sheet
    if (selectedSheet.value) {
      await onSheetChange()
    }
    await refreshReports()
  } catch (e) {
    showError(e, 'Gagal mengupload file')
  } finally {
    uploading.value = false
  }
}

async function onSheetChange() {
  if (!session.value || !selectedSheet.value) return
  clearError()
  loadingPreview.value = true
  try {
    // select sheet on backend (detects header/metadata) then load preview
    const updated = await selectSheet(session.value.id, selectedSheet.value)
    session.value = { ...session.value, ...updated }
    columns.value = updated.column_metadata || []
    await loadPreview(1)
    // reset pivot result when sheet changes
    pivotResult.value = null
    // prune config fields that no longer exist
    pruneConfig()
  } catch (e) {
    showError(e, 'Gagal memuat sheet')
  } finally {
    loadingPreview.value = false
  }
}

function pruneConfig() {
  const names = new Set(columns.value.map(c => c.name))
  config.rows = config.rows.filter(f => names.has(f.name))
  config.columns = config.columns.filter(f => names.has(f.name))
  config.values = config.values.filter(f => names.has(f.name))
  config.filters = config.filters.filter(f => !f.field || names.has(f.field))
}

async function loadPreview(page = preview.page) {
  if (!session.value || !selectedSheet.value) return
  loadingPreview.value = true
  clearError()
  try {
    const data = await previewData(session.value.id, { sheetName: selectedSheet.value, page, pageSize: preview.pageSize })
    preview.columns = data.columns || []
    preview.rows = data.rows || []
    preview.total_rows = data.total_rows || 0
    preview.page = data.page || 1
    preview.pageSize = data.page_size || preview.pageSize
    // sync columns metadata
    if (data.columns?.length) columns.value = data.columns
  } catch (e) {
    showError(e, 'Gagal memuat preview data')
  } finally {
    loadingPreview.value = false
  }
}

function buildPayload() {
  return {
    sheet_name: selectedSheet.value,
    config: {
      rows: config.rows.map(f => f.name),
      columns: config.columns.map(f => f.name),
      values: config.values.map(f => ({ field: f.name, agg: f.agg || 'sum', label: `${aggLabel(f.agg)} of ${f.name}` })),
      filters: config.filters.filter(f => f.field && f.op).map(f => ({ field: f.field, op: f.op, value: parseFilterValue(f.value) })),
    },
    options: { ...options },
  }
}

function aggLabel(agg) {
  return aggOptions.find(a => a.value === agg)?.label || agg
}

function parseFilterValue(v) {
  if (v === null || v === undefined) return v
  if (typeof v !== 'string') return v
  const s = v.trim()
  if (s === '') return ''
  // comma list for in/not_in
  if (s.includes(',')) {
    // keep as string; backend will coerce. But for in/not_in we send array.
    // We'll detect at call site by op; easier to always split when contains comma? No.
    return s
  }
  // number
  if (/^-?\d+(\.\d+)?$/.test(s)) return Number(s)
  if (s.toLowerCase() === 'true') return true
  if (s.toLowerCase() === 'false') return false
  return s
}

function normalizeFiltersForPayload(filters) {
  return filters.filter(f => f.field && f.op).map(f => {
    let value = f.value
    if (typeof value === 'string') {
      const s = value.trim()
      if ((f.op === 'in' || f.op === 'not_in') && s.includes(',')) {
        value = s.split(',').map(x => {
          const t = x.trim()
          if (/^-?\d+(\.\d+)?$/.test(t)) return Number(t)
          return t
        })
      } else {
        value = parseFilterValue(s)
      }
    }
    return { field: f.field, op: f.op, value }
  })
}

async function runPivot() {
  if (!canCompute.value) return
  clearError()
  pivotLoading.value = true
  try {
    const payload = buildPayload()
    payload.config.filters = normalizeFiltersForPayload(config.filters)
    const res = await computePivot(session.value.id, payload)
    pivotResult.value = res
  } catch (e) {
    showError(e, 'Gagal menghitung pivot')
  } finally {
    pivotLoading.value = false
  }
}

function runPivotIfReady() {
  if (canCompute.value && pivotResult.value) runPivot()
}

function toggleSortDir() {
  options.sort_dir = options.sort_dir === 'asc' ? 'desc' : 'asc'
  runPivotIfReady()
}

function setSort(col) {
  if (options.sort_by === col) {
    options.sort_dir = options.sort_dir === 'asc' ? 'desc' : 'asc'
  } else {
    options.sort_by = col
    options.sort_dir = 'asc'
  }
  runPivotIfReady()
}

async function downloadExcel() {
  if (!canCompute.value) return
  clearError()
  exportLoading.value = true
  try {
    const payload = buildPayload()
    payload.config.filters = normalizeFiltersForPayload(config.filters)
    const res = await exportPivot(session.value.id, payload)
    const blob = new Blob([res.data], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    const base = (session.value.original_filename || 'data').replace(/\.[^.]+$/, '')
    a.href = url
    a.download = `pivot_${base}.xlsx`
    document.body.appendChild(a)
    a.click()
    a.remove()
    URL.revokeObjectURL(url)
  } catch (e) {
    // blob error response may be JSON
    if (e?.response?.data instanceof Blob) {
      try {
        const text = await e.response.data.text()
        const j = JSON.parse(text)
        showError({ message: j.detail || text }, 'Gagal export')
        return
      } catch {}
    }
    showError(e, 'Gagal mengunduh file Excel')
  } finally {
    exportLoading.value = false
  }
}

function addFilter() {
  config.filters.push({ field: '', op: 'eq', value: '' })
}

function clearConfig() {
  config.rows = []
  config.columns = []
  config.values = []
  config.filters = []
  options.sort_by = null
  options.sort_dir = 'asc'
  options.show_grand_total = true
  options.show_subtotals = false
  pivotResult.value = null
}

function addFieldTo(area) {
  const name = browseField.value
  if (!name) return
  const col = columns.value.find(c => c.name === name)
  if (!col) return
  const defaultAgg = col.kind === "numeric" ? "sum" : "count"
  const item = { id: nextId(), name: col.name, kind: col.kind, agg: defaultAgg }
  if (area === "rows") config.rows.push(item)
  else if (area === "columns") config.columns.push(item)
  else if (area === "values") config.values.push(item)
  else if (area === "filters") config.filters.push({ field: col.name, op: "eq", value: "" })
  browseField.value = ""
}

function addAvailableField(col, area) {
  const defaultAgg = col.kind === "numeric" ? "sum" : "count"
  const item = { id: nextId(), name: col.name, kind: col.kind, agg: defaultAgg }
  if (area === "rows") config.rows.push(item)
  else if (area === "columns") config.columns.push(item)
  else if (area === "values") config.values.push(item)
  else if (area === "filters") config.filters.push({ field: col.name, op: "eq", value: "" })
}

function onFieldAddSelect(col, event) {
  const area = event.target.value
  if (!area) return
  addAvailableField(col, area)
  event.target.value = ''
}

async function refreshReports() {
  if (!session.value) { savedReports.value = []; return }
  try {
    savedReports.value = await listReports(session.value.id)
  } catch (e) {
    // non-fatal (db might be down)
    console.warn('load reports failed', e)
  }
}

async function saveReport() {
  if (!session.value || !canCompute.value) return
  savingReport.value = true
  clearError()
  try {
    const payload = buildPayload()
    payload.config.filters = normalizeFiltersForPayload(config.filters)
    await createReport({
      upload_session_id: session.value.id,
      name: reportName.value.trim() || 'Untitled Report',
      description: null,
      pivot_config: payload.config,
      options: payload.options,
    })
    reportName.value = ''
    await refreshReports()
  } catch (e) {
    showError(e, 'Gagal menyimpan laporan (pastikan database terhubung)')
  } finally {
    savingReport.value = false
  }
}

function loadReport(r) {
  try {
    const cfg = r.pivot_config || {}
    const opts = r.options || {}
    const colMap = new Map(columns.value.map(c => [c.name, c]))
    const toField = (name) => {
      const c = colMap.get(name)
      return { id: nextId(), name, kind: c?.kind || 'text' }
    }
    config.rows = (cfg.rows || []).map(toField)
    config.columns = (cfg.columns || []).map(toField)
    config.values = (cfg.values || []).map(v => {
      const c = colMap.get(v.field)
      return { id: nextId(), name: v.field, kind: c?.kind || 'numeric', agg: v.agg || 'sum' }
    })
    config.filters = (cfg.filters || []).map(f => ({
      field: f.field,
      op: f.op || 'eq',
      value: Array.isArray(f.value) ? f.value.join(', ') : (f.value ?? ''),
    }))
    options.show_grand_total = opts.show_grand_total ?? true
    options.show_subtotals = opts.show_subtotals ?? false
    options.sort_by = opts.sort_by ?? null
    options.sort_dir = opts.sort_dir ?? 'asc'
    options.limit = opts.limit ?? 500
    reportName.value = r.name || ''
    runPivot()
  } catch (e) {
    showError(e, 'Gagal memuat konfigurasi laporan')
  }
}

async function removeReport(id) {
  if (!confirm('Hapus laporan ini?')) return
  try {
    await deleteReport(id)
    await refreshReports()
  } catch (e) {
    showError(e, 'Gagal menghapus laporan')
  }
}

function resetAll() {
  session.value = null
  selectedSheet.value = ''
  columns.value = []
  preview.columns = []
  preview.rows = []
  preview.total_rows = 0
  preview.page = 1
  clearConfig()
  savedReports.value = []
  clearError()
}

async function loadHealth() {
  try { health.value = await getHealth() } catch { health.value = { db: { ok: false } } }
}

onMounted(async () => {
  isDark.value = document.documentElement.classList.contains('dark')
  await loadHealth()
})
</script>




