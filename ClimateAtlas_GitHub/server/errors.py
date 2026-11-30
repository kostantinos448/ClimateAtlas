class ServiceError(Exception):

    def __init__(self, code, message):

        super().__init__(message)

        self.code = code
        self.message = message

    def to_dict(self):

        return {
            "status": "error",
            "code": self.code,
            "message": self.message
        }