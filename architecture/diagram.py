SVG = '''<svg viewBox="0 0 900 520" xmlns="http://www.w3.org/2000/svg" font-family="system-ui,sans-serif">
  <defs>
    <marker id="arr" markerWidth="8" markerHeight="8" refX="6" refY="3" orient="auto">
      <path d="M0,0 L0,6 L8,3 z" fill="#64748B"/>
    </marker>
  </defs>
  <rect width="900" height="520" fill="#FAFAF7" rx="12"/>
  <text x="450" y="34" text-anchor="middle" font-size="17" font-weight="700" fill="#1C1408">PantryPilot — Multi-Agent Architecture</text>
  <text x="450" y="52" text-anchor="middle" font-size="11.5" fill="#7A6E5F">Good Neighbor Agent · AWS Strands Agents SDK · No-App SMS Interface</text>

  <!-- Volunteers -->
  <rect x="20" y="100" width="130" height="75" rx="8" fill="#FFF0E6" stroke="#C2410C" stroke-width="1.5"/>
  <text x="85" y="130" text-anchor="middle" font-size="13" font-weight="700" fill="#9A3412">Volunteers</text>
  <text x="85" y="148" text-anchor="middle" font-size="11" fill="#9A3412">SMS only</text>
  <text x="85" y="164" text-anchor="middle" font-size="11" fill="#9A3412">No app needed</text>

  <!-- Staff -->
  <rect x="750" y="100" width="130" height="75" rx="8" fill="#DCFCE7" stroke="#166534" stroke-width="1.5"/>
  <text x="815" y="130" text-anchor="middle" font-size="13" font-weight="700" fill="#14532D">Pantry Staff</text>
  <text x="815" y="148" text-anchor="middle" font-size="11" fill="#14532D">SMS updates</text>
  <text x="815" y="164" text-anchor="middle" font-size="11" fill="#14532D">Dashboard access</text>

  <!-- Scheduler -->
  <rect x="375" y="80" width="150" height="55" rx="8" fill="#F1F5F9" stroke="#94A3B8" stroke-width="1.5"/>
  <text x="450" y="105" text-anchor="middle" font-size="12" font-weight="700" fill="#475569">⏰ Scheduler</text>
  <text x="450" y="121" text-anchor="middle" font-size="10.5" fill="#64748B">Reminders · Inv. check · Report</text>

  <!-- Volunteer Agent -->
  <rect x="90" y="230" width="175" height="95" rx="8" fill="#FFF0E6" stroke="#C2410C" stroke-width="1.5"/>
  <text x="177" y="257" text-anchor="middle" font-size="12" font-weight="700" fill="#9A3412">Volunteer Agent</text>
  <text x="177" y="274" text-anchor="middle" font-size="10.5" fill="#9A3412">Intent routing (NLU)</text>
  <text x="177" y="290" text-anchor="middle" font-size="10.5" fill="#9A3412">Booking · Cancellation</text>
  <text x="177" y="306" text-anchor="middle" font-size="10.5" fill="#9A3412">Registration · Queries</text>

  <!-- Inventory Agent -->
  <rect x="362" y="230" width="175" height="95" rx="8" fill="#FEF3C7" stroke="#B45309" stroke-width="1.5"/>
  <text x="449" y="257" text-anchor="middle" font-size="12" font-weight="700" fill="#92400E">Inventory Agent</text>
  <text x="449" y="274" text-anchor="middle" font-size="10.5" fill="#92400E">Donation intake</text>
  <text x="449" y="290" text-anchor="middle" font-size="10.5" fill="#92400E">Distribution logging</text>
  <text x="449" y="306" text-anchor="middle" font-size="10.5" fill="#92400E">Critical stock alerts</text>

  <!-- Report Agent -->
  <rect x="634" y="230" width="175" height="95" rx="8" fill="#DCFCE7" stroke="#166534" stroke-width="1.5"/>
  <text x="721" y="257" text-anchor="middle" font-size="12" font-weight="700" fill="#14532D">Report Agent</text>
  <text x="721" y="274" text-anchor="middle" font-size="10.5" fill="#14532D">Weekly digest</text>
  <text x="721" y="290" text-anchor="middle" font-size="10.5" fill="#14532D">Meals served</text>
  <text x="721" y="306" text-anchor="middle" font-size="10.5" fill="#14532D">Shift coverage</text>

  <!-- Bedrock -->
  <rect x="260" y="390" width="380" height="50" rx="8" fill="#EDE9FE" stroke="#7C3AED" stroke-width="1.5"/>
  <text x="450" y="413" text-anchor="middle" font-size="12" font-weight="700" fill="#5B21B6">AWS Bedrock · Claude 3.5 Sonnet · Strands Agents SDK</text>
  <text x="450" y="429" text-anchor="middle" font-size="10.5" fill="#6D28D9">@tool decorators · Multi-agent orchestration</text>

  <!-- Storage -->
  <rect x="20" y="390" width="200" height="50" rx="8" fill="#F1F5F9" stroke="#64748B" stroke-width="1.5"/>
  <text x="120" y="413" text-anchor="middle" font-size="12" font-weight="700" fill="#334155">Storage</text>
  <text x="120" y="429" text-anchor="middle" font-size="10.5" fill="#475569">DynamoDB · SQLite (local)</text>

  <!-- Dashboard -->
  <rect x="680" y="390" width="200" height="50" rx="8" fill="#EFF6FF" stroke="#1D4ED8" stroke-width="1.5"/>
  <text x="780" y="413" text-anchor="middle" font-size="12" font-weight="700" fill="#1D4ED8">Dashboard</text>
  <text x="780" y="429" text-anchor="middle" font-size="10.5" fill="#1D4ED8">FastAPI · Twilio Webhook</text>

  <!-- AgentCore -->
  <rect x="375" y="460" width="150" height="28" rx="6" fill="#C2410C"/>
  <text x="450" y="479" text-anchor="middle" font-size="11" font-weight="700" fill="white">AWS AgentCore Deploy</text>

  <!-- Arrows -->
  <line x1="150" y1="175" x2="170" y2="230" stroke="#C2410C" stroke-width="1.5" marker-end="url(#arr)"/>
  <line x1="390" y1="135" x2="220" y2="230" stroke="#94A3B8" stroke-width="1.2" marker-end="url(#arr)" stroke-dasharray="4,3"/>
  <line x1="450" y1="135" x2="450" y2="230" stroke="#94A3B8" stroke-width="1.2" marker-end="url(#arr)" stroke-dasharray="4,3"/>
  <line x1="510" y1="135" x2="680" y2="230" stroke="#94A3B8" stroke-width="1.2" marker-end="url(#arr)" stroke-dasharray="4,3"/>
  <line x1="750" y1="155" x2="750" y2="230" stroke="#166534" stroke-width="1.5" marker-end="url(#arr)"/>
  <line x1="750" y1="165" x2="537" y2="265" stroke="#B45309" stroke-width="1.2" marker-end="url(#arr)" stroke-dasharray="4,3"/>
  <line x1="177" y1="325" x2="280" y2="390" stroke="#64748B" stroke-width="1.2" marker-end="url(#arr)"/>
  <line x1="449" y1="325" x2="449" y2="390" stroke="#7C3AED" stroke-width="1.2" marker-end="url(#arr)"/>
  <line x1="721" y1="325" x2="620" y2="390" stroke="#7C3AED" stroke-width="1.2" marker-end="url(#arr)"/>
  <line x1="177" y1="325" x2="130" y2="390" stroke="#64748B" stroke-width="1.2" marker-end="url(#arr)"/>
  <line x1="780" y1="325" x2="780" y2="390" stroke="#1D4ED8" stroke-width="1.2" marker-end="url(#arr)"/>
  <line x1="815" y1="175" x2="780" y2="390" stroke="#1D4ED8" stroke-width="1.2" marker-end="url(#arr)" stroke-dasharray="4,3"/>

  <text x="20" y="510" font-size="10" fill="#94A3B8">Solid = primary flow · Dashed = trigger · SMS interface requires zero app install for volunteers</text>
</svg>'''

import pathlib
out = pathlib.Path(__file__).parent / "pantrypilot-architecture.svg"
out.write_text(SVG)
print(f"✅ {out}")
