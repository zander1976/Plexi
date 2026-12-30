(function body: (block "{" (_)* @function.inside "}")) @function.around
(story body: (block "{" (_)* @function.inside "}")) @function.around
(rule body: (block "{" (_)* @function.inside "}")) @function.around
(layout "{" (_)* @class.inside "}") @class.around
(memory "{" (_)* @class.inside "}") @class.around
(comment)+ @comment.around
