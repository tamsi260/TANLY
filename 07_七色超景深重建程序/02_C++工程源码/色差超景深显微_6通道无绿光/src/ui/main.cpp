#include "main_window.hpp"

#include <QApplication>

int main(int argc, char* argv[]) {
    QApplication app(argc, argv);
    edof::MainWindow win;
    win.show();
    return app.exec();
}
