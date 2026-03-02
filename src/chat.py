from search import search_prompt

def main():
    print("Chat iniciado. Digite sua pergunta ou 'sair' para encerrar.")

    while True:
        question = input("\nPergunta: ").strip()

        if not question:
            print("Digite uma pergunta válida.")
            continue

        if question.lower() in {"sair", "exit", "quit"}:
            print("Encerrando chat.")
            break

        try:
            answer = search_prompt(question)
            print(f"\nResposta: {answer}")
        except Exception as error:
            print(f"Erro ao processar pergunta: {error}")
            break

if __name__ == "__main__":
    main()