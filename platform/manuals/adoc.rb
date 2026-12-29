# Convert one AsciiDoc file with Asciidoctor, for render.py. Reads JSON on stdin:
#   {"file": path, "base_dir": dir, "root": repository root, "attributes": {name: value}}
# Writes JSON on stdout: {"html", "warnings", "includes", "version"}. "includes" lists every file
# the document included or read into the page, relative to root, so render.py can check each
# one is pinned.
# Includes resolve from base_dir (the file's own directory unless the page says otherwise), as
# they do when the chapter is included from the manual's main file. Every include must stay
# inside the repository; no URI is read. No extension of the project is run, except the files
# a page lists in "extensions", which render.py has checked are in its APPROVED_EXTENSIONS (each
# approved by the owner, by repository, path and SHA-256) and are pinned and committed like an
# include.
#
# Optional, as pages.json asks:
#   "draw": {"node", "script", "modules", "tools": ["wavedrom", "bytefield"]}: diagram blocks of
#     those tools are drawn as inline SVG by draw.js (the output adds "drawn": {tool: count})
#   "bibliography": a BibTeX file in the repository: cite:[] and bibliography::[] are written by
#     bib.rb from it (the output adds "cited": count, "cited_keys" and "unshown_fields", the
#     fields of the cited entries that the list does not show)
require 'json'
require 'open3'
require 'asciidoctor'
require 'asciidoctor/extensions'

$includes = []

# A path with its symbolic links resolved, so that a link in the repository cannot point
# outside it. A file that does not exist is left to Asciidoctor, which reports it.
def manuals_real path
  File.realpath path
rescue SystemCallError
  File.expand_path path
end

class Asciidoctor::PreprocessorReader
  alias_method :manuals_resolve_include_path, :resolve_include_path
  def resolve_include_path target, attrlist, attributes
    r = manuals_resolve_include_path target, attrlist, attributes
    if ::Array === r && r[1] == :file
      path = manuals_real r[0]
      raise %(include outside the repository: #{target}) unless path.start_with?($root + '/')
      $includes << path
    end
    r
  end
end

# Files read into the page rather than included, such as an SVG image with opts=inline: they
# are listed with the includes, so they are pinned and committed too.
class Asciidoctor::AbstractNode
  alias_method :manuals_read_asset, :read_asset
  def read_asset path, opts = {}
    full = manuals_real path
    raise %(file outside the repository: #{path}) unless full.start_with?($root + '/')
    $includes << full
    manuals_read_asset path, opts
  end
end

args = JSON.parse($stdin.read)
$root = File.realpath args['root']
raise %(file outside the repository: #{args['file']}) unless manuals_real(args['file']).start_with?($root + '/')

# Diagrams: each block of a tool the page names is drawn at build time by draw.js, as static
# SVG, in place of the block. Its title becomes a figure caption, numbered as Asciidoctor numbers
# images, so the text is what the diagram extension upstream uses would show.
$drawn = Hash.new 0
if (draw = args['draw'])
  draw['tools'].each do |tool|
    Asciidoctor::Extensions.register do
      block tool.to_sym do
        on_contexts :listing, :literal
        process do |parent, reader, attrs|
          source = reader.read
          svg, err, status = Open3.capture3({ 'NODE_PATH' => draw['modules'] }, draw['node'], draw['script'], draw['modules'], tool,
                                             stdin_data: source)
          raise %(#{tool} diagram could not be drawn: #{err.strip}) unless status.success?
          $drawn[tool] += 1
          doc = parent.document
          caption = ''
          title_html = ''
          if (title = attrs['title'])
            if (label = doc.attributes['figure-caption'])
              caption = %(#{label} #{doc.counter 'figure-number'}. )
            end
            title_html = %(\n<div class="title">#{caption}#{parent.apply_title_subs title}</div>)
          end
          id = attrs['id'] ? %( id="#{attrs['id']}") : ''
          html = %(<div#{id} class="imageblock diagram" data-drawn="#{tool}">\n<div class="content">#{svg}</div>#{title_html}\n</div>)
          # The id and title stay on the block, with the caption, so that a cross-reference to the
          # diagram reads "Figure 3" (or its title), as it does to an image; a pass block does not
          # show them itself.
          block = create_pass_block parent, html, attrs.slice('id', 'title', 'reftext'), subs: nil
          block.caption = caption unless caption.empty?
          block
        end
      end
    end
  end
end

# The project's own extensions the page lists, such as the RISC-V manual's src/lib/macros.rb.
(args['extensions'] || []).each do |file|
  path = manuals_real file
  unless path.start_with?($root + '/')
    warn %(file outside the repository: #{file})
    exit 1
  end
  require path
  $includes << path
end

if args['bibliography']
  bib = manuals_real args['bibliography']
  unless bib.start_with?($root + '/')
    warn %(file outside the repository: #{args['bibliography']})
    exit 1
  end
  require_relative 'bib'
  ManualsBib.register bib
  $includes << bib
end
logger = Asciidoctor::MemoryLogger.new
Asciidoctor::LoggerManager.logger = logger
attrs = args['attributes'].merge(
  'idprefix' => '', 'idseparator' => '-', 'showtitle' => '', 'attribute-missing' => 'warn',
  'reproducible' => '', 'sectanchors!' => '', 'sectlinks!' => '', 'icons!' => '', 'toc!' => '',
  'source-highlighter!' => '', 'data-uri!' => '', 'allow-uri-read!' => '')
begin
  doc = Asciidoctor.load_file args['file'], safe: :unsafe, base_dir: args['base_dir'], standalone: false,
    attributes: attrs
  html = doc.convert
  html = ManualsBib.finish html if args['bibliography']
rescue RuntimeError => e
  if (m = e.message[/(?:\w+ diagram could not be drawn|bibliography): .*/m])
    warn m
    exit 1
  end
  m = e.message[/(?:include|file) outside the repository: .*/]
  raise unless m
  warn m
  exit 1
end
base = $root
warnings = logger.messages.map do |m|
  msg = m[:message]
  text = msg.respond_to?(:text) ? msg.text : msg.to_s
  loc = msg.respond_to?(:source_location) && msg.source_location ? %(#{msg.source_location.path}: line #{msg.source_location.lineno}: ) : ''
  %(#{m[:severity]}: #{loc}#{text}).gsub(base + '/', '')
end
includes = $includes.map { |p| p.delete_prefix(base + '/') }.uniq
out = { 'html' => html, 'warnings' => warnings, 'includes' => includes, 'version' => Asciidoctor::VERSION }
out['drawn'] = $drawn if args['draw']
out.update ManualsBib.counts if args['bibliography']
puts JSON.generate(out)
