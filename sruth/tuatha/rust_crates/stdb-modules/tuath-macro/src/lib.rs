//! Proc-macros for Tuatha SpacetimeDB 2.x modules.
//!
//! Modeled on Clockwork Labs' `BitCraftServer/packages/game/bitcraft-macro`:
//! - `#[static_data_staging_table(table_name)]` pairs every `*_desc` static
//!   syllabus/apparatus table with a `staged_<table_name>` shadow table so
//!   syllabus content can be uploaded in batches, G7-validated, and committed
//!   atomically without partial-state reads.

extern crate proc_macro;

use proc_macro::TokenStream;
use quote::quote;

/// Annotate a `*_desc` struct with `#[static_data_staging_table(my_desc)]`
/// to automatically attach a private shadow staging table
/// `#[spacetimedb::table(accessor = staged_my_desc)]` alongside its public
/// live table.
#[proc_macro_attribute]
pub fn static_data_staging_table(attr: TokenStream, input: TokenStream) -> TokenStream {
    let attr_ident = match syn::parse::<syn::Ident>(attr) {
        Ok(ident) => ident,
        Err(err) => return err.to_compile_error().into(),
    };

    let staged_name = syn::Ident::new(
        &format!("staged_{attr_ident}"),
        attr_ident.span(),
    );

    let mut ast: syn::ItemStruct = match syn::parse(input) {
        Ok(val) => val,
        Err(err) => return err.to_compile_error().into(),
    };

    ast.attrs.insert(
        0,
        syn::parse_quote! {
            #[spacetimedb::table(accessor = #staged_name)]
        },
    );

    TokenStream::from(quote!(#ast))
}
