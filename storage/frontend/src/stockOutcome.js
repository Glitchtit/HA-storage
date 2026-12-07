// Pure helper: turns the backend response of /stock/transfer, /stock/open and
// /stock/consume into a message for the user, or null when everything
// requested happened.

const TOLERANCE = 1e-9;

// Round away float noise (0.30000000000000004 -> "0.3") without printing
// trailing zeroes for whole numbers.
function fmt(n) {
  return String(Number(Number(n).toFixed(3)));
}

function closeEnough(a, b) {
  return Math.abs(a - b) <= TOLERANCE;
}

export function outcomeMessage(action, requested, data, fromName) {
  const body = data || {};
  const want = Number(requested);

  if (action === 'transfer') {
    const got = Number(body.transferred);
    if (!Number.isFinite(got) || closeEnough(got, 0)) {
      return `Nothing to transfer from ${fromName}.`;
    }
    if (Number.isFinite(want) && !closeEnough(got, want)) {
      return `Only ${fmt(got)} of ${fmt(want)} transferred from ${fromName}.`;
    }
    return null;
  }

  if (action === 'open') {
    const got = Number(body.opened);
    if (!Number.isFinite(got) || closeEnough(got, 0)) {
      return 'Nothing to open: everything is already open.';
    }
    if (Number.isFinite(want) && !closeEnough(got, want)) {
      return `Only ${fmt(got)} of ${fmt(want)} opened.`;
    }
    return null;
  }

  if (action === 'consume') {
    const remaining = Number(body.remaining_to_consume);
    if (Number.isFinite(remaining) && !closeEnough(remaining, 0)) {
      return `Only ${fmt(body.consumed)} of ${fmt(want)} consumed: not enough in stock.`;
    }
    return null;
  }

  return null;
}