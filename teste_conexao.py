import mysql.connector

print("🔍 Testando conexão com TiDB...\n")

try:
    # Configuração da conexão
    conexao = mysql.connector.connect(
        host="gateway01.us-east-1.prod.aws.tidbcloud.com",
        port=4000,
        user="4QWXUCVb7uKeBeM.root",
        password="sEKmX3k1JnK1eIC5",  # ← COLOQUE A SENHA QUE VOCÊ USAOU!
        database="stampway_reservas"
    )
    
    print("✅ CONEXÃO BEM-SUCEDIDA!\n")
    
    # Testar se consegue executar um comando
    cursor = conexao.cursor()
    cursor.execute("SELECT DATABASE()")
    banco = cursor.fetchone()
    print(f"📌 Banco conectado: {banco[0]}")
    
    cursor.execute("SELECT VERSION()")
    versao = cursor.fetchone()
    print(f"📌 Versão do banco: {versao[0]}")
    
    cursor.execute("SHOW TABLES")
    tabelas = cursor.fetchall()
    print("\n📌 Tabelas encontradas:")
    for tabela in tabelas:
        print(f"   - {tabela[0]}")
    
    cursor.close()
    conexao.close()
    
    print("\n🎉 TESTE CONCLUÍDO COM SUCESSO!")
    
except mysql.connector.Error as erro:
    print(f"❌ ERRO: {erro}")
    
except Exception as e:
    print(f"❌ ERRO INESPERADO: {e}")