// v64 uses exclusive end offsets in part names, including the short last part.
function diskPart(bytes, path, chunkSize, disk = 'c-dev') {
  const match = /^\/(?:c-dev|base)-(0|[1-9]\d*)-([1-9]\d*)\.sqfs$/.exec(path);
  if (!match || !path.startsWith('/' + disk + '-')) throw Error('Invalid part name');
  const start = Number(match[1]), end = Number(match[2]);
  if (start >= bytes.length || start % chunkSize || end !== start + chunkSize)
    throw Error('Invalid part offsets');
  return bytes.subarray(start, end);
}
module.exports = {diskPart};
