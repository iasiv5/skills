#!/usr/bin/env node
// Batch-fetch X (Twitter) tweet content via the keyless syndication API.
// No auth, no API key. Uses curl under the hood (proven reliable from servers).
//
// Usage:
//   node fetch-tweets.js <id1> <id2> ...          # IDs as args
//   echo -e "123\n456" | node fetch-tweets.js      # IDs on stdin, one per line
//   node fetch-tweets.js < ids.txt > out.txt       # batch from file
//
// Output: one record per tweet, blank-line separated. Fields: handle, name,
// url, date, favorites, replies(conversation_count), text, and (if present) quoted-tweet + article title.

var cp = require('child_process');

function fetchOne(id) {
  var url = 'https://cdn.syndication.twimg.com/tweet-result?id=' + id + '&token=0&lang=zh';
  try {
    return cp.execFileSync('curl', ['-s', '-m', '15', '-A',
      'Mozilla/5.0 (Windows NT 10.0; Win64; x64)', url], { encoding: 'utf8' });
  } catch (e) { return ''; }
}

function txt(s) { return (s || '').replace(/\s+/g, ' ').trim(); }

function formatTweet(p, id) {
  if (!p) return '### FAIL id=' + id + ' (no/empty response)\n';
  var sn = (p.user && p.user.screen_name) || '?';
  var name = (p.user && p.user.name) || '';
  var realId = p.id_str || id;
  var fav = p.favorite_count || (p.legacy && p.legacy.favorite_count) || 0;
  var rp = p.conversation_count || (p.legacy && p.legacy.conversation_count) || 0;
  var date = p.created_at || '';
  var isArticle = !!p.article;
  var urlKind = isArticle ? 'article' : 'status';
  var artId = isArticle ? (p.article.rest_id || realId) : realId;
  var lines = [];
  lines.push('### @' + sn + ' (' + name + ') | ' + (isArticle ? '[X Article] ' : '') +
    'fav=' + fav + ' replies=' + rp + ' | ' + date);
  lines.push('URL: https://x.com/' + sn + '/' + urlKind + '/' + artId);
  lines.push('TEXT: ' + txt((p.note_tweet && p.note_tweet.text) || p.text));
  if (p.quoted_tweet) {
    var q = p.quoted_tweet;
    var qsn = (q.user && q.user.screen_name) || '?';
    lines.push('QUOTED @' + qsn + ' (fav=' + (q.favorite_count || 0) + '): ' + txt(q.text));
    lines.push('QUOTED_URL: https://x.com/' + qsn + '/status/' + (q.id_str || q.id));
  }
  if (isArticle) {
    lines.push('ARTICLE_TITLE: ' + txt(p.article.title));
    lines.push('ARTICLE_PREVIEW: ' + txt(p.article.preview_text));
  }
  return lines.join('\n') + '\n';
}

// Gather IDs: from argv, or stdin if no args.
var ids = process.argv.slice(2);
if (ids.length === 0) {
  // read stdin synchronously (fs.readSync on fd 0)
  var fs = require('fs');
  var buf = '';
  try {
    var b = Buffer.alloc(4096);
    while (true) {
      var n = fs.readSync(0, b, 0, b.length, null);
      if (n === 0) break;
      buf += b.toString('utf8', 0, n);
    }
  } catch (e) { /* EOF */ }
  ids = buf.split(/\s+/).filter(function (x) { return /^\d{10,}$/.test(x); });
}

var out = [];
ids.forEach(function (id) {
  var raw = fetchOne(id);
  var p = null;
  try { p = JSON.parse(raw); } catch (e) { p = null; }
  out.push(formatTweet(p, id));
});
process.stdout.write(out.join('\n') + '\n');
