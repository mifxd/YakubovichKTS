from sqlalchemy import select, func, or_, and_
from app.base.accessor import BaseAccessor
from app.store.database.models import AdminModel, QuestionModel, GameModel, PlayerModel, UserModel

from app.core.game import engine
from app.core.sectors_descriptions import descriptions, clear_effect_description

class QuizAccessor(BaseAccessor):
    async def create_question(self, text: str, answer: str) -> QuestionModel:
        async with self.app.database.session() as session:
            new_question = QuestionModel(text=text, answer=answer)
            session.add(new_question)
            await session.commit()
            return new_question

    async def get_question_by_question_id(self, question_id: int) -> QuestionModel:
        async with self.app.database.session() as session:
            question_query = select(QuestionModel).where(QuestionModel.id == question_id)
            result = await session.execute(question_query)
            return result.scalar_one_or_none()

    async def get_random_question(self) -> QuestionModel:
        async with self.app.database.session() as session:
            query = select(QuestionModel).order_by(func.random()).limit(1)
            result = await session.execute(query)
            return result.scalar_one_or_none()

    async def get_list_of_questions(self) -> QuestionModel:
        async with self.app.database.session() as session:
            query = select(QuestionModel)
            result = await session.execute(query)
            return result.scalars().all()

    async def delete_question(self, id: int) -> bool:
        async with self.app.database.session() as session:
            query = select(QuestionModel).where(QuestionModel.id == id)
            result = await session.execute(query)
            question = result.scalar_one_or_none()
            if question:
                await session.delete(question)
                await session.commit()
                return True
            return False

    async def create_admin(self, id: int) -> AdminModel:
        async with self.app.database.session() as session:
            new_admin = AdminModel(id=id)
            session.add(new_admin)
            await session.commit()
            return new_admin

    async def is_admin(self, id: int) -> bool:
        async with self.app.database.session() as session:
            query = select(AdminModel).where(AdminModel.id == id)
            result = await session.execute(query)
            return result.scalar_one_or_none() is not None

    async def get_list_of_admins(self) -> AdminModel:
        async with self.app.database.session() as session:
            query = select(AdminModel)
            result = await session.execute(query)
            return result.scalars().all()

    async def delete_admin(self, id: int) -> bool:
        async with self.app.database.session() as session:
            query = select(AdminModel).where(AdminModel.id == id)
            result = await session.execute(query)
            admin = result.scalar_one_or_none()
            if admin:
                await session.delete(admin)
                await session.commit()
                return True
            return False

    async def check_and_register_user(self, user_id: int, username: str):
        async with self.app.database.session() as session:
            query = select(UserModel).where(UserModel.id == user_id)
            result = await session.execute(query)
            user = result.scalar_one_or_none()

            if not user:
                new_user = UserModel(id=user_id, user_name=username)
                session.add(new_user)
                await session.commit()

    async def get_all_players_in_room(self, game_id: int):
        async with self.app.database.session() as session:
            player_query = select(PlayerModel).where(PlayerModel.game_id == game_id)
            players_result = await session.execute(player_query)
            players = players_result.scalars().all()
            return players

    async def get_player_info_by_index(self, game_id: int, index: int, session):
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

    async def create_room(self, chat_id, user_id) -> GameModel:
        async with self.app.database.session() as session:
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

    async def get_active_room(self, chat_id: int, host_id: int, session) -> GameModel | None:
        query = select(GameModel).where(
            GameModel.status != "finished",
            or_(
                GameModel.chat_id == chat_id,
                GameModel.host_id == host_id
            )
        )

        result = await session.execute(query)
        return result.scalar_one_or_none()

    async def count_players_in_room(self, game_id: int, session):
        query = select(func.count(PlayerModel.user_id)).where(PlayerModel.game_id == game_id)
        result = await session.execute(query)
        return result.scalar() or 0

    async def insert_player_into_players(self, user_id: int, game_id: int, session):
        new_player = PlayerModel(
            user_id=user_id,
            game_id=game_id,
            order_index=0
        )
        session.add(new_player)
        await session.commit()

    async def is_player_in_room(self, user_id: int, game_id: int, session) -> PlayerModel:
        query = select(PlayerModel).where(
            PlayerModel.user_id == user_id,
            PlayerModel.game_id == game_id
        )
        result = await session.execute(query)
        return result.scalar_one_or_none()

    async def leave_lobby(self, user_id: int, game_id: int):
        async with self.app.database.session() as session:
            query = select(PlayerModel).where(
                PlayerModel.user_id == user_id,
                PlayerModel.game_id == game_id
            )
            result = await session.execute(query)
            player = result.scalar_one_or_none()

            if player:
                await session.delete(player)
                await session.commit()
                return True
            return False

    async def get_game_context(self, game_id: int, session):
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

    async def start_game(self, chat_id: int, user_id: int):
        async with self.app.database.session() as session:
            room = await self.get_active_room(chat_id, user_id, session)

            if chat_id < 0:
                if room:
                    if room.status == "active":
                        return {"status": "already_active"}

                    is_player = await self.is_player_in_room(user_id, room.id, session)

                    if is_player:
                        count = await self.count_players_in_room(room.id, session)
                        return {"status": "already_joined", "count": count}

                    count = await self.count_players_in_room(room.id, session)
                    if count < 3:
                        await self.insert_player_into_players(user_id=user_id, game_id=room.id, session=session)
                        count += 1

                    if count >= 3:
                        game, question = await self.activate_game(game_id=room.id)
                        return {
                            "status": "started",
                            "game": game,
                            "question": question,
                            "count": count
                        }

                    return {"status": "waiting", "count": count}

                else:
                    await self.create_room(chat_id=chat_id, user_id=user_id)
                    return {"status": "created", "count": 1}

            return {"status": "error", "message": "Игры пока проводятся только в группах!"}

    async def activate_game(self, game_id: int):
        async with self.app.database.session() as session:
            player_query = select(PlayerModel).where(PlayerModel.game_id == game_id)
            res = await session.execute(player_query)
            players = res.scalars().all()

            players_ids = [p.user_id for p in players]
            shuffled_ids = engine.shuffle_list(players_ids)

            for p in players:
                p.order_index = shuffled_ids.index(p.user_id)

            question = await self.get_random_question()

            game_query = select(GameModel).where(GameModel.id == game_id)
            game_result = await session.execute(game_query)
            game = game_result.scalar_one_or_none()
            if not game:
                return None, None

            game.status = "active"
            game.question_id = question.id
            game.current_mask = engine.setup_word_mask(question.answer)
            game.current_player_index = 0

            await session.commit()
            return game, question

    async def get_next_index(self, game_id: int, current_index: int, session) -> int:
        query = select(PlayerModel.order_index).where(PlayerModel.game_id == game_id)
        result = await session.execute(query)

        index_list = sorted([idx for idx in result.scalars()])

        if not index_list:
            return 0

        for index in index_list:
            if index > current_index:
                return index

        return index_list[0]

    async def spin_process(self, user_id: int, chat_id: int, game_id: int):
        async with self.app.database.session() as session:
            context = await self.get_game_context(game_id, session)
            if not context: return {"error": "game_not_found"}

            game, player, user = context
            next_player = {"id": user.id, "name": user.user_name}

            if player.user_id != user_id:
                return {"error": "not_your_turn", "current_player": player.user_id}

            if game.step_status != "spinning":
                return {"error": "already_spun_guess_now"}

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

                new_index = await self.get_next_index(game_id, game.current_player_index, session)
                game.current_player_index = new_index
                can_guess = False

                next_player = await self.get_player_info_by_index(game_id, new_index, session)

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

    async def guess_the_letter(self, user_id: int, game_id: int, letter: str):
        async with self.app.database.session() as session:
            context = await self.get_game_context(game_id, session)
            if not context: return {"error": "game_not_found"}

            game, player, user = context
            if player.user_id != user_id:
                return {"error": "not_your_try", "current_player": player.user_id}

            if game.step_status != "guessing":
                return {"error": "spin_the_wheel_first"}

            if letter.upper() in game.used_letters:
                return {"error": "letter_already_used"}

            question = await self.get_question_by_question_id(game.question_id)

            word = question.answer
            game.used_letters += letter.upper()

            sector_value = engine.sectors[game.current_sector]
            next_player = {"id": user.id, "name": user.user_name}

            if letter.upper() in word.upper():
                game.current_mask = engine.update_mask(word.upper(), letter.upper(), mask=game.current_mask)

                if str(sector_value).isdigit():
                    player.score += int(sector_value)

                if sector_value == "ИНВЕСТ":
                    player.score -= engine.get_random_value_invest_effect()

                if '*' not in game.current_mask:
                    game.winner_id = user_id
                    game.step_status = "finished"
                    await session.commit()
                    return {
                        "success": True,
                        "new_mask": game.current_mask,
                        "winner": user_id
                    }

                can_spin_again = True
                game.step_status = "spinning"

            else:
                if sector_value == "ДОЛЖОК":
                    players = await self.get_all_players_in_room(game_id)
                    players_scores_sum = engine.get_sum_of_scores(players)
                    player.score -= players_scores_sum

                new_index = await self.get_next_index(game_id, game.current_player_index, session)
                game.current_player_index = new_index

                next_player = await self.get_player_info_by_index(game_id, new_index, session)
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

    async def choose_the_letter(self, user_id: int, game_id: int, letter_index: int):
        async with self.app.database.session() as session:
            game, player, user = await self.get_game_context(game_id, session)

            if player.user_id != user_id:
                return {
                    "error": "not_your_try"
                }

            question = await self.get_question_by_question_id(game.question_id)
            word = question.answer
            mask = game.current_mask

            if letter_index > len(word) - 1:
                return {
                    "error": "max_index_error"
                }

            if mask[letter_index] != '*':
                return {
                    "error": "letter_is_already_opened"
                }

            game.current_mask = engine.update_mask_by_index(word, letter_index, mask)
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