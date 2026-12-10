#!/usr/bin/env node
/**
 * YT GOAT — Hybrid YouTube Studio CDP Engine
 * Handles capabilities not exposed by YouTube Data API v3:
 *   1. Live catalog dump (Longform, Shorts, Playlists) via ytcp-video-row
 *   2. 4-Phase safe bulk apply + Shorts Related Video linking (videoLinkageShortsAttribution)
 *
 * SAFETY GATE: `apply` runs in DRY-RUN by default. Pass `--confirm` ONLY after explicit user approval.
 */
import fs from 'fs';

const CDP_HTTP = process.env.YT_GOAT_CDP_URL || 'http://127.0.0.1:18801';

function parseArgs(argv) {
  const args = { _: [] };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a.startsWith('--')) {
      const k = a.slice(2);
      const next = argv[i + 1];
      if (!next || next.startsWith('--')) {
        args[k] = true;
      } else {
        args[k] = next;
        i++;
      }
    } else {
      args._.push(a);
    }
  }
  return args;
}

async function getStudioWsUrl() {
  const res = await fetch(`${CDP_HTTP}/json/list`);
  if (!res.ok) throw new Error(`Cannot reach Chrome CDP at ${CDP_HTTP}`);
  const tabs = await res.json();
  const studio = tabs.find(t => t.type === 'page' && (t.url || '').includes('studio.youtube.com'));
  if (!studio) throw new Error('No open studio.youtube.com tab found in Chrome CDP. Open YouTube Studio first.');
  return studio.webSocketDebuggerUrl;
}

function connectCdp(wsUrl) {
  return new Promise((resolve, reject) => {
    const ws = new WebSocket(wsUrl);
    let idCounter = 1;
    ws.onopen = () => {
      const send = (method, params = {}) => new Promise((res, rej) => {
        const id = idCounter++;
        const onMsg = (ev) => {
          const msg = JSON.parse(ev.data);
          if (msg.id === id) {
            ws.removeEventListener('message', onMsg);
            if (msg.error) return rej(new Error(JSON.stringify(msg.error)));
            if (msg.result?.exceptionDetails) return rej(new Error(JSON.stringify(msg.result.exceptionDetails)));
            res(msg.result?.result?.value ?? msg.result);
          }
        };
        ws.addEventListener('message', onMsg);
        ws.send(JSON.stringify({ id, method, params }));
      });
      resolve({ ws, eval: (expr) => send('Runtime.evaluate', { expression: expr, awaitPromise: true, returnByValue: true }), send });
    };
    ws.onerror = reject;
  });
}

async function cmdDump(args) {
  const wsUrl = await getStudioWsUrl();
  const cdp = await connectCdp(wsUrl);
  const data = await cdp.eval(`(async () => {
    const sleep = ms => new Promise(r => setTimeout(r, ms));
    const collect = async () => {
      const out = [];
      const seen = new Set();
      for (let p = 0; p < 20; p++) {
        const rows = Array.from(document.querySelectorAll('ytcp-video-row')).map(r => {
          const v = r.video || {};
          return {
            videoId: v.videoId,
            title: v.title || '',
            description: v.description || '',
            privacy: v.privacy,
            visibilityLabel: r.querySelector('.cell-body.tablecell-visibility')?.innerText?.trim() || '',
            dateLabel: r.querySelector('.cell-body.tablecell-date')?.innerText?.trim() || '',
            lengthSeconds: Number(v.lengthSeconds || 0),
            views: Number(v.publicMetrics?.externalViewCount || 0),
            effectiveMfk: v.mfkSettings?.effectiveMfk || '',
            relatedVideos: (v.videoLinkageShortsAttribution?.links || []).map(l => l.targetExternalVideoId),
            watchUrl: v.watchUrl || ''
          };
        });
        for (const x of rows) if (x.videoId && !seen.has(x.videoId)) { seen.add(x.videoId); out.push(x); }
        const nextBtn = document.querySelector('#navigate-after');
        if (!nextBtn || nextBtn.hasAttribute('disabled') || nextBtn.disabled) break;
        const firstBefore = rows[0]?.videoId;
        nextBtn.click();
        for (let w = 0; w < 25; w++) {
          await sleep(200);
          if (document.querySelector('ytcp-video-row')?.video?.videoId !== firstBefore) break;
        }
        await sleep(250);
      }
      return out;
    };
    return { url: location.href, items: await collect() };
  })()`);
  cdp.ws.close();
  if (args.out) {
    fs.writeFileSync(args.out, JSON.stringify(data, null, 2));
    console.log(`Dumped ${data.items.length} items from ${data.url} to ${args.out}`);
  } else {
    console.log(JSON.stringify(data, null, 2));
  }
}

async function cmdApply(args) {
  if (!args.plan) throw new Error('Missing --plan <plan.json>');
  const plan = JSON.parse(fs.readFileSync(args.plan, 'utf8'));
  const lf = plan.longforms || [];
  const sh = plan.shorts || [];
  console.log(`=== YT GOAT CDP APPLY | mode=${args.confirm ? 'EXECUTE' : 'DRY_RUN'} ===`);
  console.log(`Longforms: ${lf.length} | Shorts: ${sh.length} | Host Video: ${args['host-video'] || plan.hostVideoId}`);
  if (!args.confirm) {
    console.log('DRY RUN ONLY. Present plan to the user and pass --confirm ONLY after explicit approval.');
    return;
  }

  const hostVid = args['host-video'] || plan.hostVideoId;
  if (!hostVid) throw new Error('Missing --host-video <VIDEO_ID> (or hostVideoId in plan.json)');

  const wsUrl = await getStudioWsUrl();
  const cdp = await connectCdp(wsUrl);
  await cdp.send('Page.navigate', { url: `https://studio.youtube.com/video/${hostVid}/edit?approve_browser_access=true` });
  await new Promise(r => setTimeout(r, 3500));

  const ready = await cdp.eval(`(async () => {
    const sleep = ms => new Promise(r => setTimeout(r, ms));
    for (let w = 0; w < 40; w++) {
      if (document.querySelector('#save') && document.querySelectorAll('tp-yt-paper-radio-button').length >= 2) break;
      await sleep(250);
    }
    const baseSend = window.__origXhrSend || XMLHttpRequest.prototype.send;
    window.__origXhrSend = baseSend;
    XMLHttpRequest.prototype.send = function(body) {
      if (typeof body === 'string' && body.includes('encryptedVideoId') && window.__nextMutationOverride) {
        const orig = JSON.parse(body);
        const ov = window.__nextMutationOverride;
        window.__nextMutationOverride = null;
        const merged = {
          encryptedVideoId: ov.encryptedVideoId,
          videoReadMask: orig.videoReadMask,
          flowType: 'MDE_FLOW_TYPE_EDIT',
          ...ov.patch,
          context: orig.context,
          attestationResponseData: orig.attestationResponseData
        };
        this.addEventListener('load', () => {
          try { window.__lastMutationResponse = { status: this.status, data: JSON.parse(this.responseText) }; }
          catch (e) { window.__lastMutationResponse = { status: this.status, err: String(e) }; }
        });
        return baseSend.call(this, JSON.stringify(merged));
      }
      return baseSend.call(this, body);
    };
    window.triggerGenuineSave = async (encryptedVideoId, patch) => {
      window.__lastMutationResponse = null;
      window.__nextMutationOverride = { encryptedVideoId, patch };
      const radios = Array.from(document.querySelectorAll('tp-yt-paper-radio-button'));
      const unchecked = radios.find(r =>
        (r.getAttribute('name') === 'VIDEO_MADE_FOR_KIDS_MFK' || r.getAttribute('name') === 'VIDEO_MADE_FOR_KIDS_NOT_MFK') && !r.checked
      );
      if (unchecked) unchecked.click();
      await sleep(25);
      document.querySelector('#save').click();
      for (let w = 0; w < 80; w++) {
        await sleep(60);
        if (window.__lastMutationResponse) break;
      }
      const res = window.__lastMutationResponse;
      return {
        vid: encryptedVideoId,
        status: res?.status || 0,
        code: res?.data?.overallResult?.resultCode || 'TIMEOUT',
        linkOk: res?.data?.videoLinkageShortsAttribution?.success,
        schedOk: res?.data?.scheduledPublishing?.success
      };
    };
    return !!document.querySelector('#save');
  })()`);
  if (!ready) throw new Error('YouTube Studio edit page did not load #save button.');

  const save = async (vid, patch) => {
    let r = await cdp.eval(`window.triggerGenuineSave(${JSON.stringify(vid)}, ${JSON.stringify(patch)})`);
    if (!r || r.status !== 200 || r.code === 'TIMEOUT') {
      await new Promise(res => setTimeout(res, 600));
      r = await cdp.eval(`window.triggerGenuineSave(${JSON.stringify(vid)}, ${JSON.stringify(patch)})`);
    }
    return r;
  };

  const report = { phase1: [], phase2: [], phase3: [] };
  for (const item of lf) {
    const patch = {};
    if (item.newTitle) patch.title = { newTitle: item.newTitle };
    if (item.newDescription) patch.description = { newDescription: item.newDescription };
    if (item.newTags) patch.tags = { newTags: item.newTags };
    if (item.setUnlistedFirst) patch.privacyState = { newPrivacy: 'UNLISTED' };
    if (Object.keys(patch).length) report.phase1.push(await save(item.videoId, patch));
  }
  for (const item of sh) {
    const patchA = {};
    if (item.setNotMfk) patchA.madeForKids = { operation: 'MDE_MADE_FOR_KIDS_UPDATE_OPERATION_SET', newMfk: 'MDE_MADE_FOR_KIDS_TYPE_NOT_MFK' };
    if (item.newTitle) patchA.title = { newTitle: item.newTitle };
    if (item.newDescription) patchA.description = { newDescription: item.newDescription };
    if (item.newTags) patchA.tags = { newTags: item.newTags };
    const rA = Object.keys(patchA).length ? await save(item.videoId, patchA) : { code: 'SKIP' };

    const patchB = {};
    if (item.timeSec) {
      patchB.privacyState = { newPrivacy: 'PRIVATE' };
      patchB.scheduledPublishing = { set: { timeSec: String(item.timeSec), privacy: 'PUBLIC' } };
    }
    if (item.relatedVideoId) patchB.videoLinkageShortsAttribution = { targetExternalVideoId: [item.relatedVideoId] };
    const rB = Object.keys(patchB).length ? await save(item.videoId, patchB) : { code: 'SKIP' };
    report.phase2.push({ vid: item.videoId, rA, rB });
  }
  for (const item of lf) {
    if (item.timeSec) {
      report.phase3.push(await save(item.videoId, {
        privacyState: { newPrivacy: 'PRIVATE' },
        scheduledPublishing: { set: { timeSec: String(item.timeSec), privacy: 'PUBLIC' } }
      }));
    }
  }
  if (plan.restoreHost) {
    report.restoreHost = await save(hostVid, plan.restoreHost);
  }
  cdp.ws.close();
  console.log(JSON.stringify(report, null, 2));
}

const args = parseArgs(process.argv.slice(2));
const cmd = args._[0];
if (cmd === 'dump') {
  cmdDump(args).catch(e => { console.error(e); process.exit(1); });
} else if (cmd === 'apply') {
  cmdApply(args).catch(e => { console.error(e); process.exit(1); });
} else {
  console.log('Usage: node scripts/yt_studio_cdp.mjs <dump|apply> [options]');
  process.exit(1);
}
