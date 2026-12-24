#include <string>
#include <vector>

namespace text {

template <typename T>
class Buffer {
public:
    explicit Buffer(size_t capacity);
    ~Buffer();

    void push(const T& value) {
        items_.push_back(value);
    }

    size_t size() const;
    virtual bool empty() const { return items_.empty(); }

private:
    std::vector<T> items_;
};

std::string join(const std::vector<std::string>& parts) {
    std::string out;
    for (const auto& part : parts) {
        out += part;
    }
    return out;
}

}  // namespace text
