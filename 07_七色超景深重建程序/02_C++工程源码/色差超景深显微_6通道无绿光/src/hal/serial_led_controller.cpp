#include "edof/hal/serial_led_controller.hpp"

#include <algorithm>
#include <cmath>
#include <sstream>

#ifdef _WIN32
#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#else
#include <fcntl.h>
#include <termios.h>
#include <unistd.h>
#endif

namespace edof {

struct SerialLedController::Impl {
    std::string port_name;
    int baud_rate = 115200;
    bool connected = false;
#ifdef _WIN32
    HANDLE handle = INVALID_HANDLE_VALUE;
#else
    int fd = -1;
#endif

    bool writeLine(const std::string& line) {
        std::string payload = line + "\n";
#ifdef _WIN32
        if (handle == INVALID_HANDLE_VALUE) return false;
        DWORD written = 0;
        return WriteFile(handle, payload.data(), static_cast<DWORD>(payload.size()), &written, nullptr) != 0 &&
               written == payload.size();
#else
        if (fd < 0) return false;
        ssize_t n = ::write(fd, payload.data(), payload.size());
        return n == static_cast<ssize_t>(payload.size());
#endif
    }

    bool readLine(std::string& out) {
        out.clear();
        char ch = 0;
        for (int i = 0; i < 256; ++i) {
#ifdef _WIN32
            DWORD nread = 0;
            if (!ReadFile(handle, &ch, 1, &nread, nullptr) || nread == 0) break;
#else
            ssize_t nread = ::read(fd, &ch, 1);
            if (nread <= 0) break;
#endif
            if (ch == '\r') continue;
            if (ch == '\n') return !out.empty();
            out.push_back(ch);
        }
        return !out.empty();
    }
};

SerialLedController::SerialLedController(std::string port_name, int baud_rate)
    : impl_(std::make_unique<Impl>()) {
    impl_->port_name = std::move(port_name);
    impl_->baud_rate = baud_rate;
}

SerialLedController::~SerialLedController() {
    disconnect();
}

void SerialLedController::setPortName(const std::string& port_name) {
    if (impl_->connected) disconnect();
    impl_->port_name = port_name;
}

std::string SerialLedController::portName() const {
    return impl_->port_name;
}

bool SerialLedController::connect() {
    disconnect();
#ifdef _WIN32
    std::string win_path = impl_->port_name;
    if (win_path.rfind("\\\\.\\", 0) != 0) {
        win_path = "\\\\.\\" + win_path;
    }
    impl_->handle = CreateFileA(
        win_path.c_str(), GENERIC_READ | GENERIC_WRITE, 0, nullptr, OPEN_EXISTING, 0, nullptr);
    if (impl_->handle == INVALID_HANDLE_VALUE) {
        return false;
    }

    DCB dcb{};
    dcb.DCBlength = sizeof(DCB);
    if (!GetCommState(impl_->handle, &dcb)) {
        disconnect();
        return false;
    }
    dcb.BaudRate = static_cast<DWORD>(impl_->baud_rate);
    dcb.ByteSize = 8;
    dcb.Parity = NOPARITY;
    dcb.StopBits = ONESTOPBIT;
    if (!SetCommState(impl_->handle, &dcb)) {
        disconnect();
        return false;
    }

    COMMTIMEOUTS timeouts{};
    timeouts.ReadIntervalTimeout = 30;
    timeouts.ReadTotalTimeoutConstant = 150;
    timeouts.ReadTotalTimeoutMultiplier = 5;
    timeouts.WriteTotalTimeoutConstant = 150;
    timeouts.WriteTotalTimeoutMultiplier = 5;
    SetCommTimeouts(impl_->handle, &timeouts);
    PurgeComm(impl_->handle, PURGE_RXCLEAR | PURGE_TXCLEAR);
    impl_->connected = true;
#else
    impl_->fd = ::open(impl_->port_name.c_str(), O_RDWR | O_NOCTTY);
    if (impl_->fd < 0) return false;
    struct termios tty{};
    if (tcgetattr(impl_->fd, &tty) != 0) {
        disconnect();
        return false;
    }
    cfsetospeed(&tty, B115200);
    cfsetispeed(&tty, B115200);
    tty.c_cflag = (tty.c_cflag & ~CSIZE) | CS8;
    tty.c_cflag |= (CLOCAL | CREAD);
    tty.c_cflag &= ~(PARENB | CSTOPB);
    tty.c_lflag = 0;
    tty.c_oflag = 0;
    tty.c_cc[VMIN] = 0;
    tty.c_cc[VTIME] = 2; // 200 ms timeout
    tcsetattr(impl_->fd, TCSANOW, &tty);
    impl_->connected = true;
#endif

    // Verify STM32 firmware handshake via PING
    std::string resp;
    if (!ping(&resp)) {
        disconnect();
        return false;
    }
    return true;
}

void SerialLedController::disconnect() {
    if (impl_->connected) {
        allOff();
    }
#ifdef _WIN32
    if (impl_->handle != INVALID_HANDLE_VALUE) {
        CloseHandle(impl_->handle);
        impl_->handle = INVALID_HANDLE_VALUE;
    }
#else
    if (impl_->fd >= 0) {
        ::close(impl_->fd);
        impl_->fd = -1;
    }
#endif
    impl_->connected = false;
}

bool SerialLedController::isConnected() const {
    return impl_->connected;
}

bool SerialLedController::sendRawCommand(const std::string& cmd, std::string* response_out) {
    if (!impl_->connected) return false;
    if (!impl_->writeLine(cmd)) return false;
    std::string resp;
    if (!impl_->readLine(resp)) return false;
    if (response_out) *response_out = resp;
    return resp.rfind("OK", 0) == 0;
}

bool SerialLedController::ping(std::string* response_out) {
    std::string resp;
    bool ok = sendRawCommand("PING", &resp);
    if (response_out) *response_out = resp;
    return ok && resp.find("PONG") != std::string::npos;
}

bool SerialLedController::queryStatus(std::string* response_out) {
    return sendRawCommand("STATUS", response_out);
}

bool SerialLedController::setActiveChannel(int channel_index, float current_ma) {
    if (!impl_->connected) return false;
    if (channel_index < 0) return allOff();
    if (channel_index >= kNumChannels) return false;

    // Enforce STM32 PCB2 12V direct-drive continuous thermal safety limit (<= 300 mA)
    // Maps logical 6-channel index [0..5] -> physical STM32 channel ID {1, 2, 3, 5, 6, 7},
    // strictly skipping broken hardware CH4 (524 nm green) to avoid shorting V_DAC to GND.
    const int hw_ch = kDefaultChannelSpecs[channel_index].hardware_channel_id;
    const int safe_ma = static_cast<int>(std::clamp(std::lround(current_ma), 1L, static_cast<long>(kLedAvgMaMax)));
    std::ostringstream oss;
    oss << "ON " << hw_ch << " " << safe_ma;
    return sendRawCommand(oss.str());
}

bool SerialLedController::allOff() {
    if (!impl_->connected) return false;
    return sendRawCommand("OFF");
}

bool SerialLedController::armHardwareSequence(const std::array<float, kNumChannels>& /*exposure_ms*/) {
    if (!impl_->connected) return false;
    // Mask 0x77 = 119 (binary 1110111): enables CH1,2,3,5,6,7 and explicitly disables CH4 (0 mA)
    return sendRawCommand("SEQ 2100 119 280 280 280 0 280 280 280");
}

} // namespace edof
