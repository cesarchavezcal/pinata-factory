---
name: verify-pinata
description: Real verification skill for pinata-website. Drives runtime Playwright checks, captures responsive screenshots, enforces a 320px viewport check, and generates proof files under artifacts/<id>/verify.md.
---

# Verify Pinata Website (`verify-pinata`)

Production-grade runtime verification skill for `pinata-website` (Next.js web surface).
Every repository touched by the factory requires its own dedicated `verify-<app>` implementation.

**App:** `pinata-website`  
**Surface:** `web`  
**Harness:** `playwright`

---

## 1. Disposable Launch

Launch a disposable, isolated instance of `pinata-website` on a designated port (e.g. `3033`) and wait for the dev server to be ready:

```bash
# Start Next.js dev server on isolated port in background
npm run dev -- -p 3033 &
DEV_PID=$!

# Wait for server readiness signal
npx wait-on http://localhost:3033 --timeout 60000
```

---

## 2. Doctor Check

Verify the local instance is healthy before executing any test actions:

```bash
curl -s -o /dev/null -w "%{http_code}" http://localhost:3033 | grep -q "200" || {
  echo "Error: pinata-website dev server not responsive on http://localhost:3033"
  kill $DEV_PID 2>/dev/null || true
  exit 1
}
```

---

## 3. Playwright Test Suite & 320px Responsive Check

Execute automated Playwright verification across standard viewports and the strict 320px responsive boundary:

```bash
# Ensure artifacts directory exists for proof
mkdir -p artifacts/<work-item-id>/screenshots

# Run Playwright verification
npx playwright test --config playwright.config.ts
```

### Viewport Matrix & 320px Check

1. **Desktop**: `1280x800` (Hero, navigation, grid layout, hover interactions).
2. **Tablet**: `768x1024` (Drawer navigation, card responsiveness).
3. **Mandatory 320px Check**:
   - Viewport: `{ width: 320, height: 568 }` (smallest supported mobile form factor).
   - Horizontal Overflow Assertion: `document.documentElement.scrollWidth <= 320`.
   - Text Resilience: zero truncated labels, zero overlapping buttons, zero container clipping.
   - Screenshot Capture: `artifacts/<work-item-id>/screenshots/320px.png`.

---

## 4. Evidence Generation (`artifacts/<work-item-id>/verify.md`)

Write runtime verification results to `artifacts/<work-item-id>/verify.md`:

```markdown
# Runtime Verification: pinata-website

- **Status**: PASS (`exitCode === 0`)
- **Port**: 3033
- **Viewports Verified**: Desktop (1280px), Tablet (768px), Mobile (320px)

### 320px Viewport Check
- Horizontal overflow: NONE (`scrollWidth <= 320px`)
- Screenshot: `artifacts/<work-item-id>/screenshots/320px.png`
- Layout resilience: PASS

### Automated Playwright Run
```text
Running 12 tests using 2 workers
12 passed (4.2s)
```
```

---

## 5. Cleanup

Terminate the background process started for this run without deleting proof artifacts:

```bash
kill $DEV_PID 2>/dev/null || true
```
