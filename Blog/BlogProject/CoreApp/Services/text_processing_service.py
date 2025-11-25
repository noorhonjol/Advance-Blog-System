import os
from enum import Enum
from openai import OpenAI

from CoreApp.Services.services_utility import ServiceResponse, ResponseMessage


class CommandToModel(Enum):
    GENERATE = 'generate'
    CHECK_GRAMMAR = 'check-grammar'
    SUMMARIZE = 'summarize'


class SingletonMeta(type):

    _instances = {}

    def __call__(cls, *args, **kwargs):
        if cls not in cls._instances:
            instance = super().__call__(*args, **kwargs)
            cls._instances[cls] = instance
        return cls._instances[cls]


class TextProcessingService(metaclass=SingletonMeta):

    def __init__(self):
        self.client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

    def _text_generation_model(self, content):
        response = self.client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[
                {
                    "role": "user",
                    "content": content,
                }
            ],
            temperature=1,
            max_tokens=256,
            top_p=1,
            frequency_penalty=0,
            presence_penalty=0
        )
        return response.choices[0].message.content

    def process_post_content(self, action, post_content):
        if action == CommandToModel.GENERATE.value:
            result = self._text_generation_model(f'create post with title: {post_content}')
        elif action == CommandToModel.CHECK_GRAMMAR.value:
            result = self._text_generation_model(f'check grammar for post: {post_content} (give a sentence only)')
        elif action == CommandToModel.SUMMARIZE.value:
            result = self._text_generation_model(f'summarize post: {post_content}')
        else:
            return ServiceResponse(False, ResponseMessage.UnknownError)

        return ServiceResponse(True, ResponseMessage.GetSuccessfully, result)
