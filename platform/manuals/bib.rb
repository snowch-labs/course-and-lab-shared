# Citations for adoc.rb: the tool's own small BibTeX reader and formatter, used in place of the
# asciidoctor-bibtex extension (the owner's decision of 2026-12-28: no third-party code runs to
# format a citation, and nothing of one ships).
#
#   cite:[key], cite:[key1, key2], cite:[key(p. 4)]   "(Author, 1989)", linked to the entry
#   citenp:[key]                                        the same without the parentheses
#   bibliography::[]                                    the list of the works the page cites
#
# The page's own source names the BibTeX file (pages.json "bibliography"); it is pinned and
# committed with the page's source. Only the entries the page cites are listed, in the order of
# their labels, where the page has bibliography::[] or, if it has none, in a section headed
# "Bibliography" at the end of the page. Each entry gives the fields the file has, in a fixed
# order; LaTeX in a field is read as the text it stands for, and a LaTeX command the reader does
# not know stops the build, so that nothing is guessed.
require 'cgi'

module ManualsBib
  MARK = '<!-- manuals-bibliography -->'

  class Error < RuntimeError
    def initialize msg
      super %(bibliography: #{msg})
    end
  end

  # ------------------------------------------------------------------ reading BibTeX

  def self.parse text
    entries = {}
    strings = { 'jan' => 'January', 'feb' => 'February', 'mar' => 'March', 'apr' => 'April', 'may' => 'May',
                'jun' => 'June', 'jul' => 'July', 'aug' => 'August', 'sep' => 'September', 'oct' => 'October',
                'nov' => 'November', 'dec' => 'December' }
    i = 0
    while (at = text.index('@', i))
      m = /\A@([A-Za-z]+)\s*([{(])/.match text[at, 40]
      unless m
        i = at + 1
        next
      end
      type = m[1].downcase
      close = m[2] == '{' ? '}' : ')'
      pos = at + m[0].length
      body_end = matching text, pos - 1, m[2], close
      body = text[pos...body_end]
      i = body_end + 1
      next if type == 'comment' || type == 'preamble'
      if type == 'string'
        name, value = body.split('=', 2)
        strings[name.strip.downcase] = value_of(read_value(value, 0)[0], strings)
        next
      end
      key, rest = body.split(',', 2)
      key = key.strip
      fields = {}
      rest = rest.to_s
      j = 0
      while (fm = /\G\s*,?\s*([A-Za-z][\w-]*)\s*=\s*/.match(rest, j))
        name = fm[1].downcase
        j = fm.end(0)
        value, j = read_value rest, j
        fields[name] = value_of value, strings
      end
      entries[key] = { 'type' => type, 'key' => key, 'fields' => fields }
    end
    entries.each_value do |e|
      next unless (parent = entries[e['fields']['crossref'].to_s])
      parent['fields'].each { |k, v| e['fields'][k] ||= v }
    end
    entries
  end

  def self.matching text, open_at, open, close
    depth = 0
    k = open_at
    while k < text.length
      c = text[k]
      if c == '\\'
        k += 2
        next
      end
      depth += 1 if c == open
      if c == close
        depth -= 1
        return k if depth.zero?
      end
      k += 1
    end
    raise Error, 'an entry is not closed'
  end

  # A field's value as written: {...}, "..." or a bare word, joined with #.
  def self.read_value s, j
    parts = []
    loop do
      j += 1 while s[j] =~ /\s/
      case s[j]
      when '{'
        e = matching s, j, '{', '}'
        parts << [:text, s[(j + 1)...e]]
        j = e + 1
      when '"'
        k = j + 1
        depth = 0
        while k < s.length
          c = s[k]
          if c == '\\'
            k += 2
            next
          end
          depth += 1 if c == '{'
          depth -= 1 if c == '}'
          break if c == '"' && depth.zero?
          k += 1
        end
        parts << [:text, s[(j + 1)...k]]
        j = k + 1
      else
        w = /\G[\w.:-]+/.match(s, j)
        raise Error, %(cannot read a field near "#{s[j, 30]}") unless w
        parts << [:word, w[0]]
        j = w.end(0)
      end
      j += 1 while s[j] =~ /\s/
      break unless s[j] == '#'
      j += 1
    end
    [parts, j]
  end

  def self.value_of parts, strings
    return parts if parts.is_a? String
    parts.map do |kind, v|
      kind == :word && v !~ /\A\d+\z/ ? strings.fetch(v.downcase) { raise Error, %(unknown string #{v}) } : v
    end.join
  end

  # ------------------------------------------------------------------ LaTeX to text

  ACCENTS = { "'" => "\u0301", '`' => "\u0300", '^' => "\u0302", '"' => "\u0308", '~' => "\u0303", '=' => "\u0304",
              '.' => "\u0307", 'u' => "\u0306", 'v' => "\u030c", 'H' => "\u030b", 'c' => "\u0327", 'k' => "\u0328",
              'r' => "\u030a" }.freeze
  LETTERS = { 'ss' => 'ß', 'o' => 'ø', 'O' => 'Ø', 'aa' => 'å', 'AA' => 'Å', 'ae' => 'æ', 'AE' => 'Æ', 'oe' => 'œ',
              'OE' => 'Œ', 'l' => 'ł', 'L' => 'Ł', 'i' => 'ı', 'textendash' => '–', 'textemdash' => '—',
              'ldots' => '…', 'textregistered' => '®', 'texttrademark' => '™', 'copyright' => '©' }.freeze
  # Commands whose argument is the text: the formatting is not kept.
  WRAPPERS = %w(emph textit textbf texttt textsc textrm textsf mbox url).freeze
  SYMBOLS = { '&' => '&', '%' => '%', '_' => '_', '$' => '$', '#' => '#', '{' => "\u0001", '}' => "\u0002",
              ' ' => ' ', ',' => "\u2009", '\\' => ' ' }.freeze

  def self.text_of s, key
    s = s.dup
    s.gsub!(/\\href\{([^{}]*)\}\{([^{}]*)\}/) { $2 }
    loop do
      before = s.dup
      s.gsub!(/\\(#{WRAPPERS.join '|'})\s*\{([^{}]*)\}/) { $2 }
      s.gsub!(/\{\\(#{ACCENTS.keys.map { |a| Regexp.escape a }.join '|'})\s*\{?([A-Za-z]|\\i)\}?\}/) { accent $1, $2 }
      s.gsub!(/\\(#{ACCENTS.keys.map { |a| Regexp.escape a }.join '|'})\s*(?:\{([A-Za-z]|\\i)\}|([A-Za-z]))/) { accent $1, $2 || $3 }
      s.gsub!(/\{\\(#{LETTERS.keys.join '|'})\}|\\(#{LETTERS.keys.join '|'})(?![A-Za-z])\s?/) { LETTERS[$1 || $2] }
      s.gsub!(/\\([&%_$#{} ,\\])/) { SYMBOLS[$1] }
      break if s == before
    end
    if (cmd = s[/\\[A-Za-z]+|\\./])
      raise Error, %(entry #{key}: the LaTeX command #{cmd} is not one the tool reads)
    end
    s = s.delete('{}').tr("\u0001\u0002", '{}')
    s = s.gsub('---', '—').gsub('--', '–').gsub('``', '“').gsub("''", '”').tr('~', "\u00a0")
    s.gsub(/\s+/, ' ').strip.unicode_normalize(:nfc)
  end

  def self.accent mark, letter
    letter = 'ı' if letter == '\\i'
    letter + ACCENTS[mark]
  end

  # ------------------------------------------------------------------ formatting

  def self.names e
    raw = e['fields']['author'] || e['fields']['editor']
    return nil unless raw
    raw.split(/\s+and\s+(?![^{]*\})/).map { |n| n.strip }
  end

  def self.surname name, key
    return text_of(name, key) if name.start_with?('{') && name.end_with?('}')
    return text_of(name.split(',', 2)[0], key) if name.include?(',')
    text_of(name, key).split(' ').last
  end

  def self.display_name name, key
    if name.include?(',') && !(name.start_with?('{') && name.end_with?('}'))
      last, first = name.split(',', 2).map(&:strip)
      return text_of(%(#{first} #{last}), key)
    end
    text_of name, key
  end

  def self.label e
    key = e['key']
    f = e['fields']
    ns = names e
    who = if ns.nil?
            text_of(f['organization'] || f['institution'] || f['title'] || f['key'] || key, key)
          elsif ns.last == 'others' || ns.size > 2
            %(#{surname ns[0], key} et al.)
          elsif ns.size == 2
            %(#{surname ns[0], key} & #{surname ns[1], key})
          else
            surname ns[0], key
          end
    [who, f['year'] ? text_of(f['year'], key) : 'n.d.']
  end

  def self.anchor key
    %(bib-#{key.gsub(/[^A-Za-z0-9._:-]/, '-')})
  end

  def self.h s
    CGI.escapeHTML s
  end

  def self.reference e
    key = e['key']
    f = e['fields']
    # Every field read here is one the list shows (or, for url, shows as howpublished): counts
    # names the cited entries' other fields in the page's notes.
    used = (@used[key] ||= [])
    t = lambda do |name|
      used << name unless used.include? name
      f[name] && !f[name].strip.empty? ? text_of(f[name], key) : nil
    end
    parts = []
    ns = names e
    used << (f['author'] ? 'author' : 'editor') if ns
    if ns
      shown = ns.map { |n| n == 'others' ? 'others' : display_name(n, key) }
      who = shown.size > 1 ? %(#{shown[0..-2].join ', '} and #{shown[-1]}) : shown[0]
      who += f['author'] ? '' : (ns.size > 1 ? ' (eds.)' : ' (ed.)')
      parts << h(who)
    end
    year = t['year'] && %(#{t['year']}#{@suffix && @suffix[key]})
    when_ = [t['month'], year].compact.join(' ')
    when_ = %((#{when_.empty? ? 'n.d.' : when_}))
    body = []
    if ns
      parts << h(when_)
    else
      # No author or editor: the title leads, as the label does.
      parts << h(t['title'] || key) << h(when_)
    end
    head = sentence parts.join(' ')
    body << sentence(h(t['title'])) if t['title'] && ns
    where = []
    article = e['type'] == 'article'
    case e['type']
    when 'article'
      where << %(<em>#{h t['journal']}</em>) if t['journal']
      vol = t['volume']
      vol = %(#{vol}(#{t['number']})) if vol && t['number']
      vol ||= t['number'] && %(no. #{t['number']})
      where << h(vol) if vol
    when 'inproceedings', 'incollection', 'conference'
      where << %(In <em>#{h t['booktitle']}</em>) if t['booktitle']
    else
      where << %(<em>#{h t['booktitle']}</em>) if t['booktitle']
    end
    # The fields every kind of entry shows where it has them.
    unless article
      where << h(%(vol. #{t['volume']})) if t['volume']
      if e['type'] == 'techreport'
        where << h([t['type'] || 'Technical report', t['number']].compact.join(' ')) if t['number'] || t['type']
      else
        where << h(t['type']) if t['type']
        where << h(%(no. #{t['number']})) if t['number']
      end
    end
    where << h(t['series']) if t['series']
    where << h(%(edition #{t['edition']})) if t['edition']
    if t['pages']
      where << h(%w(inproceedings incollection conference).include?(e['type']) ? %(pp. #{t['pages']}) : t['pages'])
    end
    body << sentence(where.join(', ')) unless where.empty?
    publisher = %w(publisher institution school organization).map { |n| t[n] }.compact.uniq
    publisher << (t['address'] || t['location']) if t['address'] || t['location']
    body << sentence(h(publisher.join(', '))) unless publisher.empty?
    body << sentence(link_or_text(t['howpublished'])) if t['howpublished']
    body << sentence(h(t['note'])) if t['note']
    body << link_or_text(%(https://doi.org/#{t['doi']})) if t['doi']
    body << link_or_text(t['url']) if t['url'] && t['url'] != t['howpublished']
    %(#{head} #{body.join ' '}).strip
  end

  def self.sentence s
    s =~ /[.!?](<\/a>)?\z/ ? s : s + '.'
  end

  def self.link_or_text s
    s =~ %r{\Ahttps?://[^\s"<>]+\z} ? %(<a href="#{h s}">#{h s}</a>) : h(s)
  end

  # ------------------------------------------------------------------ the macros

  def self.register path
    @entries = parse File.read(path, encoding: 'utf-8')
    @lower = @entries.keys.to_h { |k| [k.downcase, k] }
    @cited = []
    @count = 0
    @used = {}
    # Labels that two entries share get a, b, c, in the order of their titles.
    groups = @entries.values.group_by { |e| label e }
    @suffix = {}
    groups.each_value do |es|
      next if es.size < 2
      es.sort_by { |e| text_of(e['fields']['title'] || e['key'], e['key']).downcase }.each_with_index do |e, n|
        @suffix[e['key']] = ('a'.ord + n).chr
      end
    end
    mod = self
    Asciidoctor::Extensions.register do
      %w(cite citenp).each do |name|
        inline_macro name.to_sym do
          match(/\\?#{name}:\[([^\]]*)\]/)
          process do |parent, target|
            html = mod.cite target, name == 'cite'
            create_inline parent, :quoted, html, type: :unquoted, attributes: { 'role' => 'citation' }
          end
        end
      end
      block_macro :bibliography do
        process do |parent|
          create_pass_block parent, MARK, {}, subs: nil
        end
      end
    end
  end

  def self.entry key
    k = @entries.key?(key) ? key : @lower[key.downcase]
    raise Error, %(no entry #{key} in the BibTeX file) unless k
    @entries[k]
  end

  def self.cite text, parens
    shown = text.split(',').map(&:strip).reject(&:empty?).map do |item|
      m = /\A([^(]+?)\s*(?:\((.*)\))?\z/.match item
      e = entry m[1].strip
      @count += 1
      @cited << e['key'] unless @cited.include? e['key']
      who, year = label e
      locator = m[2] ? %(, #{m[2]}) : ''
      %(<a href="##{anchor e['key']}">#{h who}, #{h year}#{@suffix[e['key']]}#{h locator}</a>)
    end
    raise Error, 'a cite macro names no entry' if shown.empty?
    parens ? %((#{shown.join '; '})) : shown.join('; ')
  end

  def self.finish html
    return html if @cited.empty? && !html.include?(MARK)
    items = @cited.map { |k| @entries[k] }.sort_by { |e| [label(e).map(&:downcase), @suffix[e['key']].to_s] }
    list = %(<ul class="bibliography">\n) +
           items.map { |e| %(<li id="#{anchor e['key']}">#{reference e}</li>) }.join("\n") + "\n</ul>"
    if html.include? MARK
      html.sub(MARK, list)
    else
      html + %(\n<div class="sect1 manuals-bibliography">\n<h2 id="bibliography">Bibliography</h2>\n<div class="sectionbody">\n#{list}\n</div>\n</div>)
    end
  end

  # The fields reference can show, for every kind of entry that has them (an entry shows
  # either its authors or, with none, its editors), and those it uses otherwise: crossref, which
  # it follows, and key, which a label falls back on. counts names, for the page's notes, every
  # field of a cited entry that its reference did not show, worked out from what it read.
  SHOWN = %w(author editor year month title journal volume number pages booktitle type series edition
             publisher institution school organization address location howpublished note doi url).freeze
  USED = %w(crossref key).freeze

  def self.counts
    unshown = @cited.flat_map do |k|
      @entries[k]['fields'].keys.reject { |n| (@used[k] || []).include?(n) || USED.include?(n) }
    end.uniq.sort
    { 'cited' => @count, 'cited_keys' => @cited, 'unshown_fields' => unshown }
  end
end
