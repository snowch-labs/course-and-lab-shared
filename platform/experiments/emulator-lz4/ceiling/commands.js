// SPDX-License-Identifier: MIT
if (profile==='full') {
  const source = ["cat > main.c <<'EOF'", '#include <stdio.h>', '', 'int main(void) {',
    '    printf("Hello, World!\\n");', '    return 0;', '}', 'EOF'].join('\n');
  await command(source+'\ntest -s main.c',/EXIT=0/);
  mark('source');
  await marks.compiler?.();
  await command('echo "" && cat main.c && echo "" && gcc -Wall -O2 main.c -o hello && echo "" && time ./hello',
    /\nHello, World!\r?\n/);
  mark('first');
  bytes.push(traffic());
  await command('gcc -Wall -O2 main.c -o again && ./again',/\nHello, World!\r?\n/);
  mark('repeat');
  await command("echo 'int main( {' > err.c && gcc -fsyntax-only err.c",/error:/,1);
}
