
error_msgs = {
    "not_your_try": lambda d: f"{d['emoji']} <b>{d['name']}</b>, cейчас не ваш ход!\n\n{d['mask']}\n⌨️ <b>{d['current']}</b>, пишите букву!",
    "not_your_turn": lambda d: f"{d['emoji']} <b>{d['name']}</b>, cейчас не ваша очередь!\n\n{d['mask']}\n⌨️ <b>{d['current']}</b>, вращайте барабан!",
    "not_your_word": lambda d: f"{d['emoji']} <b>{d['name']}</b>, cейчас не ваша очередь!\n\n{d['mask']}\n⌨️ <b>{d['current']}</b>, вращайте барабан!",
    "spin_the_wheel_first": lambda d: f"{d['emoji']} <b>{d['name']}</b>, прокрутите барабан!\n\n{d['mask']}",
    "letter_already_used": lambda d: f"{d['emoji']} <b>{d['name']}</b>, эта буква уже была, отправьте новую!\n\n{d['mask']}",
    "invalid_letter_format": lambda d: f"{d['emoji']} <b>{d['name']}</b>, отправьте, пожалуйста, букву!\n\n{d['mask']}",
    "max_index_error": lambda d: f"{d['emoji']} <b>{d['name']}</b>, вы назвали неверный номер буквы, отправьте ещ раз!\n\n{d['mask']}",
    "letter_is_already_opened": lambda d: f"{d['emoji']} <b>{d['name']}</b>, эта буквы уже открыта, назовите другой номер буквы!\n\n{d['mask']}",
    "already_spun_guess_now": lambda d: f"{d['emoji']} <b>{d['name']}</b>, вы уже прокрутили барабан, пишите букву!\n\n{d['mask']}"
}