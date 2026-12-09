#include <algorithm>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <map>
#include <string>
#include <utility>
#include <vector>

struct Record {
    std::string device, time, metric;
    int value;
};

bool digit(char c) { return c >= '0' && c <= '9'; }

bool parse(std::string s, Record& r) {
    std::string f[4];
    for (int i = 0; i < 3; ++i) {
        auto p = s.find(';');
        if (p == s.npos) return false;
        f[i] = s.substr(0, p);
        s = s.substr(p + 1);
    }
    f[3] = s;
    if (s.find(';') != s.npos) return false;
    for (auto v : f) if (v.empty()) return false;
    if (f[0].size() > 32) return false;
    for (char c : f[0]) {
        if (!digit(c) && !(c >= 'A' && c <= 'Z') &&
            !(c >= 'a' && c <= 'z') && c != '-' && c != '_') return false;
    }
    auto t = f[1];
    if (t.size() != 5 || t[2] != ':' || !digit(t[0]) || !digit(t[1]) ||
        !digit(t[3]) || !digit(t[4])) return false;
    if ((t[0]-'0')*10+t[1]-'0' > 23 || (t[3]-'0')*10+t[4]-'0' > 59) return false;
    if (f[2] != "soil_pct" && f[2] != "temp_c") return false;
    auto n = f[3];
    bool negative = n.front() == '-';
    if (negative) n = n.substr(1);
    if (n.empty() || n.size() > 3) return false;
    int value = 0;
    for (char c : n) {
        if (!digit(c)) return false;
        value = value * 10 + c - '0';
    }
    if (negative) value = -value;
    if (f[2] == "soil_pct" ? (value < 0 || value > 100) : (value < -50 || value > 150)) return false;
    r = {std::string(f[0]), std::string(t), std::string(f[2]), value};
    return true;
}

struct Stats {
    int min, max;
    std::int64_t sum = 0, count = 0;
    void add(int v) {
        if (!count) min = max = v;
        else { min = std::min(min, v); max = std::max(max, v); }
        sum += v;
        ++count;
    }
    std::string mean() const {
        // Считаем сотые целыми числами, чтобы точно округлить половину от нуля.
        auto magnitude = sum < 0 ? -sum : sum;
        auto scaled = magnitude * 100;
        auto cents = scaled / count;
        if ((scaled % count) * 2 >= count) ++cents;
        auto fraction = std::to_string(cents % 100);
        return std::string(sum < 0 && cents != 0 ? "-" : "") +
            std::to_string(cents / 100) + "." +
            (fraction.size() == 1 ? "0" : "") + fraction;
    }
};

int main(int argc, char** argv) {
    std::ios::sync_with_stdio(false);
    if (argc != 2) { std::cerr << "Usage: telemetry <input.csv>\n"; return 1; }
    std::ifstream input(argv[1], std::ios::binary);
    if (!input) { std::cerr << "Cannot open CSV: " << argv[1] << '\n'; return 1; }
    std::map<std::pair<std::string, std::string>, Stats> summary;
    std::vector<Record> alerts;
    std::string line;
    Record r;
    while (std::getline(input, line)) {
        // Убираем CR только в составе перевода строки CRLF.
        if (!input.eof() && !line.empty() && line.back() == '\r') line.pop_back();
        if (!parse(line, r)) continue;
        summary[{r.device, r.metric}].add(r.value);
        if (r.value > (r.metric == "soil_pct" ? 80 : 70)) alerts.push_back(r);
    }
    if (input.bad()) { std::cerr << "CSV read error\n"; return 1; }
    for (const auto& [key, s] : summary)
        std::cout << "SUMMARY;" << key.first << ';' << key.second << ';'
                  << s.min << ';' << s.max << ';' << s.mean() << '\n';
    for (const auto& a : alerts)
        std::cout << "ALERT;" << a.device << ';' << a.time << ';' << a.metric << ';' << a.value << '\n';
    std::cout.flush();
    if (!std::cout) { std::cerr << "Output write error\n"; return 1; }
}
