" Colors for Plexi, made by ./plexi editor colors
if exists("b:current_syntax") | finish | endif
syn keyword plexiWord add after and announce announces arguments as at before below by changes choose clear constant contract count def dt dt2 each everything expects file find for from gpu has in inbox into layout load many meanwhile meets memory named near nearest not of on or order otherwise outside packed part promises read remove repeat result return room save says shows skip slope spill stop story sum table take tell to together told touching until use uses wait when where with within without
syn keyword plexiType bool byte double float int int64 mat4 short text ushort vec3 vec4
syn keyword plexiValue bits carriage_return false newline quote tab true
syn match plexiNumber /\<\d\+\(\.\d\+\)\?\([eE][+-]\?\d\+\|[fpnumkMGT]\>\)\?/
syn match plexiCall /\<\h\w*\ze(/
syn match plexiMember /\.\@1<=\h\w*/
syn match plexiName /\(\<def \)\@4<=\h\w*/
syn region plexiText start=/"/ end=/"/ oneline
syn match plexiComment "//.*$"
hi def link plexiWord Statement
hi def link plexiType Type
hi def link plexiValue Boolean
hi def link plexiNumber Number
hi def link plexiCall Function
hi def link plexiName Function
hi def link plexiText String
hi def link plexiComment Comment
setlocal commentstring=//\ %s
let b:current_syntax = "plexi"
