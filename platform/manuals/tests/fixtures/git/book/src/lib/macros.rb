# A project's own Asciidoctor extension, as the RISC-V manual has in src/lib/macros.rb
# (written for these tests): insn:add[rd, rs1] is written "ADD rd, rs1".
require 'asciidoctor/extensions'

Asciidoctor::Extensions.register do
  inline_macro :insn do
    process do |parent, name, attrs|
      args = attrs.select { |k, _| k.is_a? Integer }.values
      text = name.upcase + (args.empty? ? '' : " #{args.join ', '}")
      create_inline parent, :quoted, text, type: :monospaced
    end
  end
end
