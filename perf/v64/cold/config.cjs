const pin = '096b47806949684bf87c0d9589738a8fdf05c945f2cc224a8aa34e391b26463a';
module.exports = {
  url: 'http://127.0.0.1:8422/course/linux/', pin,
  fingerprint: pin + ':q35:768:1:offline:serial9p:rc2:1',
  executablePath: process.env.CHROMIUM || '/usr/bin/chromium',
};
module.exports.donor = (file, browser) => {
  const meta = JSON.parse(require('node:fs').readFileSync(file,'utf8'));
  if (meta.fingerprint !== module.exports.fingerprint || meta.browser !== browser ||
      !/^donor[0-9]+$/.test(meta.id) || !Number.isSafeInteger(meta.size) ||
      meta.size < 1 || meta.size > 64*1024*1024 || !/^[a-f0-9]{64}$/.test(meta.sha))
    throw Error('Incompatible donor');
  return meta;
};
