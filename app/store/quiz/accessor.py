from sqlalchemy import select, func, or_, and_, delete, column
from app.base.accessor import BaseAccessor
from app.store.database.models import AdminModel, QuestionModel, GameModel, PlayerModel, UserModel

from app.core.game import engine
from app.core.sectors_descriptions import descriptions, clear_effect_description

from functools import wraps
from datetime import datetime, timedelta, timezone

def with_session(method):
    @wraps(method)
    async def wrapper(self, *args, **kwargs):
        session = kwargs.get("session")

        if session is not None:
            return await method(self, *args, **kwargs)

        async with self.app.database.session() as session:
            kwargs["session"] = session
            return await method(self, *args, **kwargs)
    return wrapper

class AdminAccessor:
    @with_session
    async def create_admin(self, id: int, session=None) -> AdminModel:
        new_admin = AdminModel(id=id)
        session.add(new_admin)
        await session.commit()
        return new_admin

    @with_session
    async def is_admin(self, id: int, session=None) -> bool:
        query = select(AdminModel).where(AdminModel.id == id)
        result = await session.execute(query)
        return result.scalar_one_or_none() is not None

    @with_session
    async def get_list_of_admins(self, session=None) -> AdminModel:
        query = select(AdminModel)
        result = await session.execute(query)
        return result.scalars().all()

    @with_session
    async def delete_admin(self, id: int, session=None) -> bool:
        query = delete(AdminModel).where(AdminModel.id == id)
        result = await session.execute(query)

        await session.commit()
        return result.rowcount > 0

class QuestionAccessor:
    @with_session
    async def get_question_by_question_id(self, question_id: int, session=None) -> QuestionModel:
        question_query = select(QuestionModel).where(QuestionModel.id == question_id)
        result = await session.execute(question_query)
        return result.scalar_one_or_none()

    @with_session
    async def get_random_question(self, session=None) -> QuestionModel:
        query = select(QuestionModel).order_by(func.random()).limit(1)
        result = await session.execute(query)
        return result.scalar_one_or_none()

    @with_session
    async def create_question(self, text: str, answer: str, session=None) -> QuestionModel:
        new_question = QuestionModel(text=text, answer=answer)
        session.add(new_question)
        await session.commit()
        return new_question

    @with_session
    async def get_list_of_questions(self, session=None) -> QuestionModel:
        query = select(QuestionModel)
        result = await session.execute(query)
        return result.scalars().all()

    @with_session
    async def delete_question(self, id: int, session=None) -> bool:
        query = delete(QuestionModel).where(QuestionModel.id == id)
        result = await session.execute(query)

        await session.commit()
        return result.rowcount > 0

class PlayerAccessor:
    @with_session
    async def check_and_register_user(self, user_id: int, username: str, session=None):
        query = select(UserModel).where(UserModel.id == user_id)
        result = await session.execute(query)
        user = result.scalar_one_or_none()

        if not user:
            new_user = UserModel(id=user_id, user_name=username)
            session.add(new_user)
            await session.commit()

    @with_session
    async def get_all_players_in_room(self, game_id: int, session=None):
        player_query = select(PlayerModel).where(PlayerModel.game_id == game_id)
        players_result = await session.execute(player_query)
        players = players_result.scalars().all()
        return players

    @with_session
    async def get_player_info_by_index(self, game_id: int, index: int, session=None):
        query = (
            select(UserModel.id, UserModel.user_name)
            .select_from(PlayerModel)
            .join(UserModel, UserModel.id == PlayerModel.user_id)
            .where(
                PlayerModel.game_id == game_id,
                PlayerModel.order_index == index
            )
        )
        result = await session.execute(query)
        row = result.first()

        if row:
            return {"id": row.id, "name": row.user_name}
        return {"id": None, "name": "Неизвестно"}

    @with_session
    async def count_players_in_room(self, game_id: int, session=None):
        query = select(func.count(PlayerModel.user_id)).where(PlayerModel.game_id == game_id)
        result = await session.execute(query)
        return result.scalar() or 0

    @with_session
    async def insert_player_into_players(self, user_id: int, game_id: int, session=None):
        new_player = PlayerModel(
            user_id=user_id,
            game_id=game_id,
            order_index=0
        )
        session.add(new_player)
        await session.commit()

    @with_session
    async def is_player_in_room(self, user_id: int, game_id: int, session=None) -> PlayerModel:
        query = select(PlayerModel).where(
            PlayerModel.user_id == user_id,
            PlayerModel.game_id == game_id
        )
        result = await session.execute(query)
        return result.scalar_one_or_none()

    @with_session
    async def get_chat_statistics(self, chat_id: int, session=None):
        chat_id_str = str(chat_id)
        alt_id = int(chat_id_str.replace("-100", "-")) if chat_id_str.startswith("-100") else int(
            chat_id_str.replace("-", "-100"))
        ids_to_check = [int(chat_id), alt_id]

        games_count_query = select(func.count(GameModel.id)).where(
            GameModel.chat_id.in_(ids_to_check),
            GameModel.status == "finished"
        )
        games_res = await session.execute(games_count_query)
        total_games = games_res.scalar() or 0

        group_top_query = (
            select(UserModel.user_name, func.count(GameModel.id).label("wins"))
            .join(UserModel, UserModel.id == GameModel.winner_id)
            .where(GameModel.chat_id.in_(ids_to_check))
            .group_by(UserModel.id, UserModel.user_name)
            .order_by(column("wins").desc())
            .limit(3)
        )
        group_res = await session.execute(group_top_query)
        group_players = group_res.all()

        global_top_query = (
            select(UserModel.user_name, UserModel.score)
            .where(UserModel.score > 0)
            .order_by(UserModel.score.desc())
            .limit(3)
        )
        global_res = await session.execute(global_top_query)
        global_players = global_res.all()

        return {
            "type": "group",
            "total_games": total_games,
            "group_top": [{"name": p.user_name, "wins": p.wins} for p in group_players],
            "global_top": [{"name": p.user_name, "score": p.score} for p in global_players]
        }

class GameAccessor:
    @with_session
    async def create_room(self, chat_id, user_id, session=None) -> GameModel:
        new_game = GameModel(
            chat_id=chat_id,
            host_id=user_id,
        )
        session.add(new_game)
        await session.flush()

        new_player = PlayerModel(
            user_id=user_id,
            game_id=new_game.id,
            order_index=0
        )
        session.add(new_player)
        await session.commit()
        return new_game

    @with_session
    async def get_active_room(self, chat_id: int, host_id: int, session=None) -> GameModel | None:
        query = select(GameModel).where(
            GameModel.chat_id == chat_id,
            GameModel.status != "finished"
        )

        result = await session.execute(query)
        return result.scalar_one_or_none()

    @with_session
    async def leave_lobby(self, user_id: int, game_id: int, session=None) -> bool:
        query = delete(PlayerModel).where(
            PlayerModel.user_id == user_id,
            PlayerModel.game_id == game_id
        )

        result = await session.execute(query)
        await session.commit()

        return result.rowcount > 0

    @with_session
    async def get_game_context(self, game_id: int, session=None):
        query = select(GameModel, PlayerModel, UserModel).join(
            PlayerModel,
            and_(
                PlayerModel.game_id == GameModel.id,
                PlayerModel.order_index == GameModel.current_player_index
            )
        ).join(
            UserModel, UserModel.id == PlayerModel.user_id
        ).where(GameModel.id == game_id)

        result = await session.execute(query)
        return result.first()

    @with_session
    async def start_game(self, chat_id: int, user_id: int, session=None):
        room = await self.get_active_room(chat_id=chat_id, host_id=user_id, session=session)

        if chat_id < 0:
            if room:
                if room.status == "active":
                    return {"status": "already_active"}

                is_player = await self.is_player_in_room(user_id=user_id, game_id=room.id, session=session)

                if is_player:
                    count = await self.count_players_in_room(game_id=room.id, session=session)
                    return {"status": "already_joined", "count": count}

                count = await self.count_players_in_room(game_id=room.id, session=session)
                if count < 3:
                    await self.insert_player_into_players(user_id=user_id, game_id=room.id, session=session)
                    count += 1

                if count >= 3:
                    game, question = await self.activate_game(game_id=room.id, session=session)
                    return {
                        "status": "started",
                        "game": game,
                        "question": question,
                        "count": count
                    }

                return {"status": "waiting", "count": count}

            else:
                await self.create_room(chat_id=chat_id, user_id=user_id, session=session)
                return {"status": "created", "count": 1}

        return {"status": "error", "message": "Игры пока проводятся только в группах!"}

    @with_session
    async def activate_game(self, game_id: int, session=None):
        player_query = select(PlayerModel).where(PlayerModel.game_id == game_id)
        res = await session.execute(player_query)
        players = res.scalars().all()

        players_ids = [p.user_id for p in players]
        shuffled_ids = engine.shuffle_list(players_ids)

        for p in players:
            p.order_index = shuffled_ids.index(p.user_id)

        question = await self.get_random_question(session=session)

        game_query = select(GameModel).where(GameModel.id == game_id)
        game_result = await session.execute(game_query)
        game = game_result.scalar_one_or_none()
        if not game:
            return None, None

        game.status = "active"
        game.question_id = question.id
        game.current_mask = engine.setup_word_mask(question.answer)
        game.current_player_index = 0

        game.last_action_at = datetime.now(timezone.utc).replace(tzinfo=None)

        await session.commit()
        return game, question

    @with_session
    async def get_next_index(self, game_id: int, current_index: int, session=None) -> int:
        query = select(PlayerModel.order_index).where(PlayerModel.game_id == game_id)
        result = await session.execute(query)

        index_list = sorted([idx for idx in result.scalars()])

        if not index_list:
            return 0

        for index in index_list:
            if index > current_index:
                return index

        return index_list[0]

    @with_session
    async def handle_timeouts(self, session=None):
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        timeout_limit = now - timedelta(seconds=60)

        query = select(GameModel).where(
            GameModel.status == "active",
            GameModel.last_action_at < timeout_limit
        )
        res = await session.execute(query)
        expired_games = res.scalars().all()

        results = []
        for game in expired_games:
            player_query = select(PlayerModel, UserModel).join(
                UserModel, UserModel.id == PlayerModel.user_id
            ).where(
                PlayerModel.game_id == game.id,
                PlayerModel.order_index == game.current_player_index
            )
            p_res = await session.execute(player_query)
            player_row = p_res.first()

            action_note = ""
            current_mask = game.current_mask

            if player_row:
                player, user = player_row.PlayerModel, player_row.UserModel
                player.missed_turns += 1

                if player.missed_turns >= 2:
                    game.question_id = None
                    await session.execute(delete(PlayerModel).where(PlayerModel.id == player.id))
                    await session.flush()
                    action_note = f"🚫 <b>{user.user_name}</b> удален из игры за инактив!"
                else:
                    action_note = f"⏰ <b>{user.user_name}</b> пропустил ход (1/2)."
            else:
                action_note = "⏰ Игрок не найден, ход передается следующему."

            remaining_players_count = await self.count_players_in_room(game.id, session=session)

            if remaining_players_count < 2:
                game.status = "finished"
                game.question_id = None
                await session.execute(delete(PlayerModel).where(PlayerModel.game_id == game.id))

                results.append({
                    "error": "timeout",
                    "chat_id": game.chat_id,
                    "message": f"{action_note}\n\n⚠️ Игра завершена: мало участников.",
                    "current_mask": current_mask,
                    "is_finished": True
                })
                continue

            new_index = await self.get_next_index(game.id, game.current_player_index, session=session)
            game.current_player_index = new_index
            game.last_action_at = datetime.now(timezone.utc).replace(tzinfo=None)
            game.step_status = "spinning"

            next_p = await self.get_player_info_by_index(game.id, new_index, session=session)

            results.append({
                "error": "timeout",
                "chat_id": game.chat_id,
                "message": f"{action_note}\n\n🌟 Ход переходит к <b>{next_p['name']}</b>.",
                "current_mask": current_mask,
                "is_finished": False
            })

        await session.commit()
        return results

    @with_session
    async def spin_process(self, user_id: int, chat_id: int, game_id: int, session=None):
        row = await self.get_game_context(game_id=game_id, session=session)
        if not row:
            return {"error": "game_not_found"}

        game = row.GameModel
        player = row.PlayerModel
        user = row.UserModel

        game.last_action_at = datetime.now(timezone.utc).replace(tzinfo=None)
        player.missed_turns = 0

        next_player = {"id": user.id, "name": user.user_name}

        if player.user_id != user_id:
            return {"error": "not_your_turn" if game.step_status == "spinning" else "not_your_try",
            "current_player": user.user_name, "current_mask": game.current_mask}

        if game.step_status != "spinning":
            return {"error": "already_spun_guess_now", "current_player": user.user_name, "current_mask": game.current_mask}

        sector = engine.spin()
        game.current_sector = sector["win_index"]
        value = sector["value"]

        can_guess = True
        game.step_status = "guessing"
        description = descriptions.get(value, "")

        if value == "ИНВЕСТ":
            player.effect = "invest" if player.effect != "invest" else "without"
            if player.effect == "without":
                description = clear_effect_description

        if value in ["БАНКРОТ", "НАЛОГ", "0", "СДВИГ", "КОММУНИЗМ"]:
            players_query = select(PlayerModel).where(PlayerModel.game_id == game_id)
            players_res = await session.execute(players_query)
            players = players_res.scalars().all()

            if value == "БАНКРОТ":
                player.score = 0
            elif value == "НАЛОГ":
                player.score = engine.decrease_score_by_tax(player.score)
            elif value == "КОММУНИЗМ":
                average = engine.get_average_score(players)
                for p in players:
                    p.score = average
            elif value == "СДВИГ":
                player_scores = engine.get_scores_list(players)
                shuffled_scores = engine.shuffle_list(player_scores)
                for p, new_score in zip(players, shuffled_scores):
                    p.score = new_score

            new_index = await self.get_next_index(game_id=game_id, current_index=game.current_player_index,
                                                  session=session)
            game.current_player_index = new_index
            can_guess = False
            game.step_status = "spinning"
            next_player = await self.get_player_info_by_index(game_id=game_id, index=new_index, session=session)

        elif value == "+":
            game.step_status = "choosing_letter"

        await session.commit()
        return {
            "value": value,
            "can_guess": can_guess,
            "player_score": player.score,
            "description": description,
            "next_player_id": next_player["id"],
            "next_player_name": next_player["name"]
        }

    @with_session
    async def guess_the_letter(self, user_id: int, game_id: int, letter: str, session=None):
        row = await self.get_game_context(game_id=game_id, session=session)
        if not row:
            return {"error": "game_not_found"}

        game = row.GameModel
        player = row.PlayerModel
        user = row.UserModel

        game.last_action_at = datetime.now(timezone.utc).replace(tzinfo=None)
        player.missed_turns = 0

        if not letter or len(letter.strip()) != 1:
            return {"error": "invalid_letter_format", "current_player": user.user_name, "current_mask": game.current_mask}

        if player.user_id != user_id:
            return {"error": "not_your_try", "current_player": user.user_name, "current_mask": game.current_mask}

        if game.step_status != "guessing":
            return {"error": "spin_the_wheel_first", "current_player": user.user_name, "current_mask": game.current_mask}

        if letter.upper() in game.used_letters:
            return {"error": "letter_already_used", "current_player": user.user_name, "current_mask": game.current_mask}

        question = await self.get_question_by_question_id(question_id=game.question_id, session=session)
        word = question.answer
        game.used_letters += letter.upper()
        sector_value = engine.sectors[game.current_sector]
        next_player = {"id": user.id, "name": user.user_name}

        if letter.upper() in word.upper():
            game.current_mask = engine.update_mask(word.upper(), letter.upper(), mask=game.current_mask)

            if str(sector_value).isdigit() and player.effect == 'without':
                player.score += int(sector_value) * game.current_mask.count(letter.upper())

            if sector_value == "ИНВЕСТ" or player.effect == "invest":
                player.score = engine.decrease_score_by_tax(player.score)

            if '*' not in game.current_mask:
                game.winner_id = user_id
                game.status = "finished"
                game.question_id = None
                user.score += player.score
                await session.execute(delete(PlayerModel).where(PlayerModel.game_id == game_id))
                await session.commit()
                return {"success": True, "new_mask": game.current_mask, "winner": user_id, "score": player.score}

            can_spin_again = True
            game.step_status = "spinning"
        else:
            if sector_value == "ДОЛЖОК":
                players = await self.get_all_players_in_room(game_id=game_id)
                players_scores_sum = engine.get_sum_of_scores(players)
                player.score -= players_scores_sum

            new_index = await self.get_next_index(game_id=game_id, current_index=game.current_player_index,
                                                  session=session)
            game.current_player_index = new_index
            next_player = await self.get_player_info_by_index(game_id=game_id, index=new_index, session=session)
            can_spin_again = False
            game.step_status = "spinning"

        await session.commit()
        return {
            "success": letter.upper() in word.upper(),
            "new_mask": game.current_mask,
            "can_spin_again": can_spin_again,
            "next_player_id": next_player["id"],
            "next_player_name": next_player["name"],
            "score": player.score
        }

    @with_session
    async def choose_the_letter(self, user_id: int, game_id: int, letter_index: int, session=None):
        row = await self.get_game_context(game_id=game_id, session=session)
        if not row:
            return {"error": "game_not_found"}

        game = row.GameModel
        player = row.PlayerModel
        user = row.UserModel

        game.last_action_at = datetime.now(timezone.utc).replace(tzinfo=None)
        player.missed_turns = 0

        letter_index = letter_index - 1

        if game.step_status != "choosing_letter":
            return {"error": "get_plus_sector_first", "current_player": user.user_name, "current_mask": game.current_mask}

        if player.user_id != user_id:
            curr_p = await self.get_player_info_by_index(game_id=game.id, index=game.current_player_index,
                                                         session=session)
            return {"error": "not_your_try", "current_player": curr_p["name"], "current_mask": game.current_mask}

        question = await self.get_question_by_question_id(question_id=game.question_id, session=session)
        word = question.answer
        mask = game.current_mask

        if letter_index > len(word) - 1:
            return {"error": "max_index_error", "current_player": user.user_name, "current_mask": game.current_mask}

        if mask[letter_index] != '*':
            return {"error": "letter_is_already_opened", "current_player": user.user_name,
                    "current_mask": game.current_mask}

        game.current_mask = engine.update_mask_by_index(word, letter_index, mask)

        if '*' not in game.current_mask:
            game.winner_id = user_id
            game.status = "finished"
            game.question_id = None
            user.score += player.score
            await session.execute(delete(PlayerModel).where(PlayerModel.game_id == game_id))
            await session.commit()
            return {"success": True, "new_mask": game.current_mask, "winner": user_id, "score": player.score}

        game.step_status = 'spinning'
        await session.commit()

        return {
            "success": True,
            "new_mask": game.current_mask,
            "can_spin_again": True,
            "score": player.score,
            "next_player_id": user.id,
            "next_player_name": user.user_name
        }

    @with_session
    async def decision_to_guess_word(self, user_id: int, game_id: int, session=None):
        row = await self.get_game_context(game_id=game_id, session=session)
        if not row:
            return {"error": "game_not_found"}

        game = row.GameModel
        player = row.PlayerModel
        user = row.UserModel

        current_status = game.step_status

        if player.user_id != user_id:
            return {"error": "not_your_turn" if current_status == "spinning" else "not_your_try",
                    "current_player": user.user_name,
                    "current_mask": game.current_mask}

        game.step_status = "guessing_word"
        game.last_action_at = datetime.now(timezone.utc).replace(tzinfo=None)

        await session.commit()
        return {"success": True}

    @with_session
    async def guess_the_word(self, user_id: int, game_id: int, word, session=None):
        row = await self.get_game_context(game_id=game_id, session=session)
        if not row:
            return {"error": "game_not_found"}

        game = row.GameModel
        player = row.PlayerModel
        user = row.UserModel

        if player.user_id != user_id:
            return {"error": "not_your_word",
                    "current_player": user.user_name,
                    "current_mask": game.current_mask}

        game.last_action_at = datetime.now(timezone.utc).replace(tzinfo=None)
        player.missed_turns = 0

        question = await self.get_question_by_question_id(question_id=game.question_id, session=session)
        target_word = question.answer.upper()
        guess = word.strip().upper()

        if guess == target_word:
            game.winner_id = user_id
            game.status = "finished"
            game.current_mask = target_word
            game.question_id = None

            player.score += 500
            user.score += player.score

            await session.execute(delete(PlayerModel).where(PlayerModel.game_id == game_id))
            await session.commit()

            return {
                "success": True,
                "new_mask": game.current_mask,
                "winner": user_id,
                "score": player.score
            }
        else:
            await session.execute(delete(PlayerModel).where(
                PlayerModel.game_id == game_id,
                PlayerModel.user_id == user_id
            ))
            await session.flush()

            remaining = await self.count_players_in_room(game_id, session=session)

            if remaining < 2:
                game.status = "finished"
                game.question_id = None
                await session.execute(delete(PlayerModel).where(PlayerModel.game_id == game_id))
                await session.commit()
                return {
                    "success": False,
                    "new_mask": game.current_mask,
                    "game_over": True,
                    "guess": guess,
                    "score": player.score
                }

            new_index = await self.get_next_index(game_id=game_id, current_index=game.current_player_index,
                                                  session=session)
            game.current_player_index = new_index
            game.step_status = "spinning"

            next_player = await self.get_player_info_by_index(game_id=game_id, index=new_index, session=session)

            await session.commit()
            return {
                "success": False,
                "game_over": False,
                "guess": guess,
                "exited_user_name": user.user_name,
                "current_player": next_player["name"],
                "current_mask": game.current_mask
            }

class QuizAccessor(BaseAccessor, AdminAccessor, QuestionAccessor, PlayerAccessor, GameAccessor):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)