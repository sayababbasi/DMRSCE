import sys

file_path = r'd:\MY FYP\Project Code\DMRSCE-main\frontend\app\dashboard\admin\page.tsx'

with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# StatusBadge
content = content.replace("'bg-emerald-500/10 text-emerald-400 border-emerald-500/20'", "'bg-emerald-50 text-emerald-700 border-emerald-200'")
content = content.replace("'bg-amber-500/10 text-amber-400 border-amber-500/20'", "'bg-amber-50 text-amber-700 border-amber-200'")
content = content.replace("'bg-red-500/10 text-red-400 border-red-500/20'", "'bg-red-50 text-red-700 border-red-200'")

# GlassCard
content = content.replace("className={`bg-slate-800/60 backdrop-blur-xl border border-slate-700/50 rounded-2xl shadow-xl ${className}`}", "className={`bg-white border border-slate-200 rounded-2xl shadow-sm ${className}`}")

# kpiStyles
content = content.replace("bg: 'bg-indigo-500/10',  text: 'text-indigo-400'", "bg: 'bg-indigo-50',  text: 'text-indigo-600'")
content = content.replace("bg: 'bg-purple-500/10',  text: 'text-purple-400'", "bg: 'bg-purple-50',  text: 'text-purple-600'")
content = content.replace("bg: 'bg-sky-500/10',     text: 'text-sky-400'", "bg: 'bg-sky-50',     text: 'text-sky-600'")
content = content.replace("bg: 'bg-emerald-500/10', text: 'text-emerald-400'", "bg: 'bg-emerald-50', text: 'text-emerald-600'")
content = content.replace("bg: 'bg-amber-500/10',   text: 'text-amber-400'", "bg: 'bg-amber-50',   text: 'text-amber-600'")
content = content.replace("bg: 'bg-rose-500/10',    text: 'text-rose-400'", "bg: 'bg-rose-50',    text: 'text-rose-600'")

# modelConfig
content = content.replace("gradient: 'from-purple-500/10 to-indigo-500/10'", "gradient: 'from-purple-50 to-indigo-50'")
content = content.replace("gradient: 'from-sky-500/10 to-cyan-500/10'", "gradient: 'from-sky-50 to-cyan-50'")
content = content.replace("gradient: 'from-emerald-500/10 to-teal-500/10'", "gradient: 'from-emerald-50 to-teal-50'")
content = content.replace("gradient: 'from-rose-500/10 to-pink-500/10'", "gradient: 'from-rose-50 to-pink-50'")

# Main Container
content = content.replace("className=\"min-h-screen bg-gradient-to-br from-slate-900 via-slate-900 to-slate-800 text-white\"", "className=\"min-h-screen bg-transparent text-slate-900\"")

# Header section rewrite
old_header = '''      {/* ── Header ──────────────────────────────────────────── */}
      <div className=\"border-b border-slate-800 bg-slate-900/80 backdrop-blur-xl sticky top-0 z-30\">
        <div className=\"max-w-7xl mx-auto px-4 sm:px-6 py-4 flex items-center justify-between\">
          <div className=\"flex items-center gap-4\">
            <div className=\"w-10 h-10 rounded-xl bg-gradient-to-br from-indigo-500 to-purple-600 flex items-center justify-center shadow-lg shadow-indigo-500/20\">
              <Shield className=\"w-5 h-5 text-white\" />
            </div>
            <div>
              <h1 className=\"text-lg font-bold text-white tracking-tight\">Admin Control Panel</h1>
              <p className=\"text-xs text-slate-500\">
                {data.system.app_name} v{data.system.version}
                {lastRefresh && <span className=\"ml-2\">· Updated {timeAgo(lastRefresh.toISOString())}</span>}
              </p>
            </div>
          </div>
          <button
            onClick={fetchData}
            disabled={loading}
            className=\"flex items-center gap-2 px-4 py-2 bg-slate-800 hover:bg-slate-700 border border-slate-700 rounded-xl text-sm font-medium text-slate-300 transition-all disabled:opacity-50\"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            Refresh
          </button>
        </div>
      </div>'''

new_header = '''      {/* ── Header ──────────────────────────────────────────── */}
      <div className=\"mb-6 lg:mb-8 flex flex-col sm:flex-row sm:items-center justify-between gap-4\">
        <div>
          <h1 className=\"text-3xl lg:text-4xl font-bold text-slate-900 mb-2 bg-gradient-to-r from-primary-600 to-secondary-600 bg-clip-text text-transparent\">
            Admin Control Panel
          </h1>
          <p className=\"text-base lg:text-lg text-slate-600\">
            {data.system.app_name} v{data.system.version}
            {lastRefresh && <span className=\"ml-2\">· Updated {timeAgo(lastRefresh.toISOString())}</span>}
          </p>
        </div>
        <button
          onClick={fetchData}
          disabled={loading}
          className=\"flex items-center justify-center gap-2 px-4 py-2.5 bg-white hover:bg-slate-50 border border-slate-200 rounded-xl text-sm font-medium text-slate-700 transition-all disabled:opacity-50 shadow-sm w-full sm:w-auto\"
        >
          <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          Refresh Dashboard
        </button>
      </div>'''
content = content.replace(old_header, new_header)

# Guards
content = content.replace('bg-slate-900', 'bg-transparent')
content = content.replace('text-red-400', 'text-red-500')
content = content.replace('text-white', 'text-slate-900')
content = content.replace('text-slate-400', 'text-slate-500')
content = content.replace('text-slate-300', 'text-slate-800')

# Card headers
content = content.replace('hover:bg-slate-700/20', 'hover:bg-slate-50')
content = content.replace('border-slate-700/30', 'border-slate-100')
content = content.replace('border-slate-700/20', 'border-slate-100')
content = content.replace('border-slate-700/50', 'border-slate-200')
content = content.replace('bg-slate-900/50', 'bg-slate-50/50')
content = content.replace('bg-slate-800/80', 'bg-white/80')
content = content.replace('bg-slate-800/40', 'bg-white')
content = content.replace('bg-slate-900/80', 'bg-white/80')

# Specific adjustments
content = content.replace('text-indigo-400', 'text-indigo-600')
content = content.replace('text-purple-400', 'text-purple-600')
content = content.replace('text-amber-400', 'text-amber-600')
content = content.replace('text-sky-400', 'text-sky-600')
content = content.replace('text-emerald-400', 'text-emerald-600')
content = content.replace('text-blue-400', 'text-blue-600')
content = content.replace('text-rose-400', 'text-rose-600')
content = content.replace('text-red-400', 'text-red-600')

# Content Stats
content = content.replace('text-slate-900 mb-1', 'text-slate-900 mb-1') # Ensure text-slate-900

# User Stats Backgrounds
content = content.replace("bg: 'bg-indigo-500/10'", "bg: 'bg-indigo-50'")
content = content.replace("bg: 'bg-emerald-500/10'", "bg: 'bg-emerald-50'")
content = content.replace("bg: 'bg-amber-500/10'", "bg: 'bg-amber-50'")
content = content.replace("bg-amber-500/10", "bg-amber-50")
content = content.replace("bg-emerald-500/10", "bg-emerald-50")
content = content.replace("bg-red-500/10", "bg-red-50")
content = content.replace("bg-sky-500/10", "bg-sky-50")
content = content.replace("bg-purple-500/10", "bg-purple-50")
content = content.replace("bg-indigo-500/10", "bg-indigo-50")

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)
print('Theme applied successfully.')
