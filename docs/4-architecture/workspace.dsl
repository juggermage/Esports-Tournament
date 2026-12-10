workspace "Esports Tournament" "Реєстрація гравців, розклад і результати кіберспортивного турніру." {

    model {
        player = person "Player" "Реєструється на турнір і переглядає розклад матчів."
        organizer = person "Organizer" "Призначає матчі та фіксує їхні результати."

        esportsTournament = softwareSystem "Esports Tournament" "Керує реєстраціями, розкладом і результатами матчів." {
            webApp = container "Web App" "Показує розклад і результати, приймає реєстрації й дані від організатора." "HTML, JavaScript" "Browser"
            api = container "API" "Перевіряє й зберігає результати матчів, публікує їх і повторює невдалі публікації." "Python"
            database = container "Database" "Зберігає гравців, організаторів, турніри, реєстрації, матчі й записи для повторної публікації." "SQLite" "Database"
        }

        discordBot = softwareSystem "Discord Bot" "Сторонній сервіс, який публікує рахунок і переможця в Discord-каналі турніру." "External"

        player -> webApp "Реєструється та дивиться розклад через"
        organizer -> webApp "Планує матчі та вносить результати через"
        webApp -> api "Запитує та оновлює дані через" "JSON/HTTP"
        api -> database "Читає та записує дані в" "SQL"
        api -> discordBot "Публікує результати через" "HTTPS"
    }

    views {
        systemContext esportsTournament "context" {
            include *
            autolayout tb
        }

        container esportsTournament "containers" {
            include *
            autolayout tb
        }

        styles {
            element "Person" {
                shape Person
                background #08427b
                color #ffffff
            }
            element "Software System" {
                background #dbeafe
                color #16324f
            }
            element "External" {
                background #5b6573
                color #ffffff
            }
            element "Container" {
                background #2269a8
                color #ffffff
            }
            element "Database" {
                shape Cylinder
            }
            element "Browser" {
                shape WebBrowser
            }
        }
    }
}
