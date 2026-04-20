import pymysql

# MariaDB 접속 정보
DB_HOST = "192.168.204.20"
DB_USER = "cjulib"
DB_PASS = "security"
DB_PORT = 3306
DB_NAME = "cju"


def get_connection():
    try:
        conn = pymysql.connect(
            host=DB_HOST,
            user=DB_USER,
            password=DB_PASS,
            port=DB_PORT,
            database=DB_NAME,
            charset="utf8mb4",
            cursorclass=pymysql.cursors.DictCursor
        )
        return conn
    except pymysql.MySQLError as e:
        print("데이터베이스 연결 실패:", e)
        return None


def select_all():
    conn = get_connection()
    if conn is None:
        return

    try:
        with conn.cursor() as cursor:
            sql = """
            SELECT 
                g.id_grade,
                m.seq,
                m.name,
                m.id,
                g.subject,
                g.score,
                g.term,
                g.reg_date
            FROM grades g
            JOIN member m ON g.member_seq = m.seq
            ORDER BY g.id_grade
            """
            cursor.execute(sql)
            rows = cursor.fetchall()

            print("\n--- [ 성적 전체 목록 ] ---")
            print("번호 | 이름(ID)             | 과목명               | 점수 | 학기    | 등록일")
            print("----------------------------------------------------------------------------")

            if not rows:
                print("등록된 성적 정보가 없습니다.")
            else:
                for row in rows:
                    id_grade = row["id_grade"]
                    name = row["name"]
                    user_id = row["id"]
                    subject = row["subject"]
                    score = row["score"]
                    term = row["term"]
                    reg_date = str(row["reg_date"]).split(" ")[0]

                    name_id = f"{name}({user_id})"
                    print(f"{id_grade:<4} | {name_id:<20} | {subject:<20} | {score:<4} | {term:<7} | {reg_date}")

            print("----------------------------------------------------------------------------")

    except pymysql.MySQLError as e:
        print("전체조회 중 오류 발생:", e)

    finally:
        conn.close()


def select_one():
    conn = get_connection()
    if conn is None:
        return

    try:
        with conn.cursor() as cursor:
            seq = input("조회할 학생 번호(seq) 입력: ").strip()

            sql_student = """
            SELECT seq, name, id
            FROM member
            WHERE seq = %s
            """
            cursor.execute(sql_student, (seq,))
            student = cursor.fetchone()

            if student is None:
                print("해당 학생 번호(seq)의 학생이 존재하지 않습니다.")
                return

            sql_grades = """
            SELECT subject, score, term
            FROM grades
            WHERE member_seq = %s
            ORDER BY id_grade
            """
            cursor.execute(sql_grades, (seq,))
            grades = cursor.fetchall()

            if not grades:
                print(f"\n--- [ {student['name']} 학생의 성적 리포트 ] ---")
                print(f"- 아이디: {student['id']}")
                print("- 학기: 없음")
                print("---------------------------")
                print("등록된 성적 정보가 없습니다.")
                print("---------------------------")
                print("평균 점수: 0점")
                return

            term = grades[0]["term"]
            total = sum(row["score"] for row in grades)
            avg = total / len(grades)

            print(f"\n--- [ {student['name']} 학생의 성적 리포트 ] ---")
            print(f"- 아이디: {student['id']}")
            print(f"- 학기: {term}")
            print("---------------------------")

            for i, row in enumerate(grades, start=1):
                print(f"{i}. {row['subject']}: {row['score']}점")

            print("---------------------------")
            print(f"평균 점수: {avg:.1f}점")

    except pymysql.MySQLError as e:
        print("번호조회 중 오류 발생:", e)

    finally:
        conn.close()


def insert_grade():
    conn = get_connection()
    if conn is None:
        return

    try:
        with conn.cursor() as cursor:
            print("\n--- [ 성적 데이터 추가 ] ---")
            seq = input("- 학생 번호(seq) 입력: ").strip()
            subject = input("- 과목명 입력: ").strip()
            score = int(input("- 점수 입력: ").strip())
            term = input("- 학기 입력(예: 2026-1): ").strip()

            sql_member = "SELECT seq, name FROM member WHERE seq = %s"
            cursor.execute(sql_member, (seq,))
            member = cursor.fetchone()

            if member is None:
                print("[시스템] 해당 학생 번호(seq)의 학생이 존재하지 않습니다.")
                return

            sql_insert = """
            INSERT INTO grades (member_seq, subject, score, term, reg_date)
            VALUES (%s, %s, %s, %s, NOW())
            """
            cursor.execute(sql_insert, (seq, subject, score, term))
            conn.commit()

            print()
            print(f"[시스템] '{member['name']}' 학생의 '{subject}' 성적이 성공적으로 등록되었습니다.")

    except ValueError:
        print("[시스템] 점수는 숫자로 입력해야 합니다.")
    except pymysql.MySQLError as e:
        print("성적 추가 중 오류 발생:", e)

    finally:
        conn.close()


def delete_grade():
    conn = get_connection()
    if conn is None:
        return

    try:
        with conn.cursor() as cursor:
            id_grade = input("삭제할 성적의 고유 ID(id_grade) 입력: ").strip()

            sql_check = """
            SELECT subject
            FROM grades
            WHERE id_grade = %s
            """
            cursor.execute(sql_check, (id_grade,))
            row = cursor.fetchone()

            if row is None:
                print("[시스템] 해당 성적 데이터가 존재하지 않습니다.")
                return

            subject = row["subject"]

            confirm = input("정말로 삭제하시겠습니까? (y/n): ").strip().lower()

            if confirm != "y":
                print("[시스템] 삭제가 취소되었습니다.")
                return

            sql_delete = "DELETE FROM grades WHERE id_grade = %s"
            cursor.execute(sql_delete, (id_grade,))
            conn.commit()

            print()
            print(f"[시스템] {id_grade}번 성적 데이터가 삭제되었습니다. (대상: {subject})")

    except pymysql.MySQLError as e:
        print("성적 삭제 중 오류 발생:", e)

    finally:
        conn.close()


def update_grade():
    conn = get_connection()
    if conn is None:
        return

    try:
        with conn.cursor() as cursor:
            id_grade = input("수정할 성적의 고유 ID(id_grade) 입력: ").strip()

            sql_check = """
            SELECT subject, score
            FROM grades
            WHERE id_grade = %s
            """
            cursor.execute(sql_check, (id_grade,))
            row = cursor.fetchone()

            if row is None:
                print("[시스템] 해당 성적 데이터가 존재하지 않습니다.")
                return

            old_subject = row["subject"]
            old_score = row["score"]

            print(f"--- 현재 정보: {old_subject} ({old_score}점) ---")
            new_score = int(input("- 수정할 점수 입력: ").strip())

            sql_update = """
            UPDATE grades
            SET score = %s
            WHERE id_grade = %s
            """
            cursor.execute(sql_update, (new_score, id_grade))
            conn.commit()

            print()
            print(f"[시스템] 성적 수정이 완료되었습니다. ({old_score}점 -> {new_score}점)")

    except ValueError:
        print("[시스템] 점수는 숫자로 입력해야 합니다.")
    except pymysql.MySQLError as e:
        print("성적 수정 중 오류 발생:", e)

    finally:
        conn.close()


def main_menu():
    while True:
        print("\n--- [ 성적 관리 시스템 ] ---")
        print("1. 전체조회")
        print("2. 번호조회")
        print("3. 성적 추가")
        print("4. 성적 삭제")
        print("5. 성적 수정")
        print("6. 종료")
        print("---------------------------")

        choice = input("메뉴 선택: ").strip()

        if choice == "1":
            select_all()
        elif choice == "2":
            select_one()
        elif choice == "3":
            insert_grade()
        elif choice == "4":
            delete_grade()
        elif choice == "5":
            update_grade()
        elif choice == "6":
            print("프로그램을 종료합니다. 감사합니다.")
            break
        else:
            print("잘못된 선택입니다. 다시 입력해주세요.")


if __name__ == "__main__":
    main_menu()