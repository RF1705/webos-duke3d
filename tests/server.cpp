#include "api.hpp"
int main(int argc,char** argv){
    if(argc!=3) return 1;
    Manager m;
    m.roots=[&]{return Roots{{"TV",argv[1]},{"USB",argv[2]},{"RO",string(argv[1])+"-ro"}};};
    m.setup("12345678");
    return !m.server.listen("127.0.0.1",18994);
}
