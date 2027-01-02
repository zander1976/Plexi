"""The one kind of error the compiler reports."""


ITS_OWN = "_its_own_"         # physics_its_own_spring is the layout physics.spring, see homes.py


class CompileError(Exception):
    def __init__(self, line, message):
        message = message.replace(ITS_OWN, ".") if isinstance(message, str) else message
        super().__init__(line, message)
        self.line = line
        self.message = message
        self.file = None        # filled in by the first one to know

    def __str__(self):
        where = "" if self.file in (None, "main") else f"{self.file}.plexi, "
        return f"{where}line {self.line}: {self.message}"
