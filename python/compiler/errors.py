"""The one kind of error the compiler reports."""


class CompileError(Exception):
    def __init__(self, line, message):
        super().__init__(line, message)
        self.line = line
        self.message = message
        self.file = None        # filled in by the first one to know

    def __str__(self):
        where = "" if self.file in (None, "main") else f"{self.file}.plexi, "
        return f"{where}line {self.line}: {self.message}"
