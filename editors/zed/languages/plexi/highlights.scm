; What the server says later is more exact: it knows what every name is

(comment) @comment
(number) @number
(index) @number
(text) @string
(boolean) @boolean
(operator) @operator
(rate) @operator
(keyword) @keyword

[ "layout" "file" "memory" "constant" "table" "contract" "outside" "def" "story" "use" "when" "says" "skip" "of" "for" "room" "inbox" "packed" "touching" "named" "near" "by"
  "on" "gpu" "and" "many" "shows" "told" "announces" "uses" "promises" ] @keyword

[ "{" "}" "(" ")" ] @punctuation.bracket
[ "," "." ] @punctuation.delimiter
[ "=" "->" ] @operator

(word) @variable
(member) @property
(type) @type
((word) @type (#any-of? @type "int" "float" "bool" "byte" "short" "ushort" "text" "vec3" "vec4" "mat4"))

(call function: (path (word) @function .))
(call function: (path (member) @function .))
(call function: (behind (member) @function .))
((call function: (path . (word) @type .)) (#any-of? @type "vec3" "vec4" "mat4"))

(use name: (identifier) @namespace)
(outside name: (identifier) @namespace)
(layout name: (identifier) @type)
(file_layout name: (identifier) @type)
(field name: (identifier) @property)
(file_field name: (identifier) @property)
(group name: (identifier) @variable.special)
(table name: (identifier) @variable.special)
(constant name: (identifier) @constant)
(signature name: (identifier) @function)
(story name: (identifier) @function)
(parameter name: (identifier) @variable.parameter)
