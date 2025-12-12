from aiogram.fsm.state import StatesGroup, State


class OnboardingStates(StatesGroup):
    waiting_for_brief_button = State()       # ждём кнопку «Ознакомился»
    waiting_for_sure_confirm = State()      # «Точно ознакомился?» да/нет
    waiting_for_util_bags_answer = State()  # вопрос про биоразлагаемые мешочки
    waiting_for_about_self = State()        # текст про себя (имя, возраст, вуз, сильные стороны)
    waiting_for_rules_confirm = State()     # кнопка «Все понятно» после условий


class ReportStates(StatesGroup):
    waiting_for_2gis = State()
    waiting_for_facade_photo = State()
    waiting_for_inside_photo = State()
    waiting_for_knowing = State()
    waiting_for_comment = State()
